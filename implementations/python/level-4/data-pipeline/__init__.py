"""
data-pipeline — Level 4 Primitive

ETL engine with extract-transform-load stages, parallel workers,
error policies (stop/skip/dead-letter), and monitoring.

Composes from L3: pipeline, queue, worker, monitor, cache
Composes from L2: result
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
import hashlib
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Dict, List, Optional, Union,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_pipeline_mod = _load_module('l4_dp_pipeline', os.path.join(_l3, 'pipeline', '__init__.py'))
_queue_mod = _load_module('l4_dp_queue', os.path.join(_l3, 'queue', '__init__.py'))
_worker_mod = _load_module('l4_dp_worker', os.path.join(_l3, 'worker', '__init__.py'))
_monitor_mod = _load_module('l4_dp_monitor', os.path.join(_l3, 'monitor', '__init__.py'))
_cache_mod = _load_module('l4_dp_cache', os.path.join(_l3, 'cache', '__init__.py'))
Cache = _cache_mod.Cache

# ─── L2 imports ───────────────────────────────────────────────────────────────

_result_mod = _load_module('l4_dp_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

_emitter_mod = _load_module('l4_dp_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

# ─── Data types ───────────────────────────────────────────────────────────────

@dataclass
class StageConfig:
    name: str
    fn: Callable[[Any], Any]  # sync or async
    filter_fn: Optional[Callable[[Any], bool]] = None
    concurrency: int = 1


@dataclass
class SourceConfig:
    name: str
    extract: Callable[[], Any]  # returns list or async iterable


@dataclass
class DestConfig:
    name: str
    load: Callable[[Any], Any]  # sync or async


@dataclass
class DataPipelineConfig:
    sources: Dict[str, SourceConfig] = field(default_factory=dict)
    stages: List[StageConfig] = field(default_factory=list)
    destinations: Dict[str, DestConfig] = field(default_factory=dict)
    error_policy: str = 'skip'  # 'stop', 'skip', 'dead-letter'
    dedup: bool = False


@dataclass
class PipelineStats:
    running: bool = False
    processed: int = 0
    failed: int = 0
    skipped: int = 0
    throughput: float = 0.0  # records/sec
    dead_letter: List[Any] = field(default_factory=list)


# ─── Data Pipeline ────────────────────────────────────────────────────────────

class DataPipeline:
    """
    ETL pipeline composing L3 pipeline, queue, worker, monitor, and cache.

    Usage:
        dp = data_pipeline(DataPipelineConfig(
            sources={'csv': SourceConfig(name='csv', extract=read_csv)},
            stages=[StageConfig(name='transform', fn=transform)],
            destinations={'db': DestConfig(name='db', load=write_db)},
        ))
        await dp.start()
        await dp.stop()
    """

    def __init__(self, config: DataPipelineConfig):
        self._config = config
        self._emitter = Emitter()
        self._stats = PipelineStats()
        self._running = False
        self._stopped = False  # set by a failure under the 'stop' policy
        self._task: Optional[asyncio.Task] = None
        self._start_time: Optional[float] = None
        self._dedup_cache = Cache(max_size=10000) if config.dedup else None
        self._replaying = False
        self._semaphore = asyncio.Semaphore(max(s.concurrency for s in config.stages) if config.stages else 1)

    async def __aenter__(self) -> 'DataPipeline':
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.stop()

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._stopped = False
        self._stats.running = True
        self._start_time = time.monotonic()
        self._task = asyncio.get_running_loop().create_task(self._run())

    async def stop(self) -> None:
        self._running = False
        self._stats.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    def status(self) -> Dict[str, Any]:
        elapsed = (time.monotonic() - self._start_time) if self._start_time else 0
        throughput = self._stats.processed / elapsed if elapsed > 0 else 0
        return {
            'running': self._stats.running,
            'processed': self._stats.processed,
            'failed': self._stats.failed,
            'skipped': self._stats.skipped,
            'throughput': throughput,
            'dead_letter_count': len(self._stats.dead_letter),
        }

    async def process_record(self, record: Any) -> Union[Ok, Err]:
        """Process a single record through all stages and destinations."""
        if self._stopped:  # under 'stop', nothing after the first failure is looked at
            return err(RuntimeError('pipeline stopped by a failure'))
        # Dedup check
        if self._dedup_cache is not None:
            record_key = hashlib.sha256(repr(record).encode()).hexdigest()
            if not self._replaying and self._dedup_cache.has(record_key):
                self._stats.skipped += 1
                return ok({'skipped': True, 'reason': 'duplicate'})
            self._dedup_cache.set(record_key, True)

        current = record

        for stage in self._config.stages:
            # Filter
            # Until 29 Nov 2026 a filter that raised let the record through; it is now a failure
            # of the stage, like the transform raising.
            try:
                if stage.filter_fn is not None and not stage.filter_fn(current):
                    self._stats.skipped += 1
                    self._emitter.emit('record:skipped', {'record': record, 'stage': stage.name})
                    return ok({'skipped': True, 'stage': stage.name})
                async with self._semaphore:
                    result = stage.fn(current)
                    if asyncio.iscoroutine(result):
                        result = await result
                    current = result
            except Exception as e:
                return self._failed(record, stage.name, e)

        # Load to destinations. Until 29 Nov 2026 a failed load was counted as failed and as
        # processed both, went to no dead letter, and under 'skip' the record was reported done.
        for dest_name, dest in self._config.destinations.items():
            try:
                result = dest.load(current)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                return self._failed(record, f'load:{dest_name}', e)

        self._stats.processed += 1
        self._emitter.emit('record:processed', {'record': record, 'output': current})
        return ok(current)

    def _failed(self, record: Any, stage: str, e: Exception) -> Union[Ok, Err]:
        """One failure of a record, handled by the error policy: 'stop' ends the run."""
        self._stats.failed += 1
        self._emitter.emit('stage:error', {'stage': stage, 'error': e, 'record': record})
        self._emitter.emit('record:failed', {'record': record, 'error': e, 'stage': stage})
        if self._config.error_policy == 'stop':
            self._stopped = True
            return err(e)
        if self._config.error_policy == 'dead-letter':
            self._stats.dead_letter.append({'record': record, 'error': str(e), 'stage': stage})
            return err(e)
        return ok({'skipped': True, 'error': str(e)})

    async def process_batch(self, records: List[Any]) -> List[Union[Ok, Err]]:
        """Process a batch of records, parallelized with semaphore-limited concurrency."""
        if self._config.error_policy == 'stop':
            # Sequential for stop policy — must halt on first error
            results = []
            for record in records:
                result = await self.process_record(record)
                results.append(result)
                if isinstance(result, Err):
                    break
            return results

        # Parallel for skip / dead-letter policies
        tasks = [self.process_record(record) for record in records]
        return list(await asyncio.gather(*tasks))

    async def replay(self, records: List[Any], start: int = 0, end: Optional[int] = None) -> List[Union[Ok, Err]]:
        """Reprocess records: they bypass the deduplication check, and are remembered as seen.
        Until 29 Nov 2026 the replayed records were not remembered, so a later run loaded again a
        record that had been seen only in a replay.

        `start` and `end` are the spec's replay(from, to): positions in the records given, counted
        from 0, `start` included and `end` not (decided 30 Nov 2026; Python's pipeline is handed its
        records, so the source's output is the list itself). Without them the whole list is replayed."""
        if start < 0 or (end is not None and end < 0):
            raise ValueError('replay: a position is 0 or more')
        records = records[start:end]
        self._replaying = True
        self._stopped = False
        try:
            return await self.process_batch(records)
        finally:
            self._replaying = False

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)

    def dead_letter(self) -> List[Any]:
        return list(self._stats.dead_letter)

    # ── Internal ──────────────────────────────────────────────────────────────

    async def _run(self) -> None:
        """Main extraction loop."""
        try:
            for source_name, source in self._config.sources.items():
                if not self._running:
                    break
                try:
                    data = source.extract()
                    if asyncio.iscoroutine(data):
                        data = await data

                    # Until 29 Nov 2026 the run went on after a failure under 'stop'.
                    for record in (data if isinstance(data, list) else [data]):
                        if not self._running or self._stopped:
                            break
                        await self.process_record(record)
                except Exception as e:
                    self._emitter.emit('stage:error', {'stage': f'extract:{source_name}', 'error': e})
                if self._stopped:
                    break
            # Until 29 Nov 2026 a run that had ended still said it was running.
            self._running = False
            self._stats.running = False
            self._emitter.emit('pipeline:complete', self.status())
        except asyncio.CancelledError:
            pass


# ─── Factory ──────────────────────────────────────────────────────────────────

def data_pipeline(config: Optional[DataPipelineConfig] = None) -> DataPipeline:
    """Create a data pipeline."""
    return DataPipeline(config or DataPipelineConfig())


__all__ = [
    'data_pipeline',
    'DataPipeline',
    'DataPipelineConfig',
    'StageConfig',
    'SourceConfig',
    'DestConfig',
    'PipelineStats',
]
