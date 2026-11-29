// The TypeScript cli-tool on the command lines of scripts/cli_diff.py.
import { readFileSync } from 'node:fs';
import { cliTool } from '../implementations/typescript/level-5/cli-tool/cli-tool';

const lines = JSON.parse(readFileSync(0, 'utf8')) as string[][];
(async () => {
  let seen: { path: string[]; opts: Record<string, unknown>; args: string[] } | null = null;
  const handler = (path: string[]) => (ctx: any) => {
    seen = { path, opts: ctx.options, args: ctx.args };
    if (ctx.args.includes('boom')) throw new Error('boom');
    return 'done';
  };
  const cli = cliTool({
    name: 't', version: '1',
    globalOptions: [{ name: 'v', alias: 'v', description: '', type: 'boolean' }, { name: 'o', alias: 'o', description: '', type: 'string' }],
    commands: [
      { name: 'a', description: '', handler: handler(['a']), options: [{ name: 'x', alias: 'x', description: '', type: 'boolean' }],
        subcommands: [{ name: 'b', description: '', handler: handler(['a', 'b']), options: [{ name: 'y', alias: 'y', description: '', type: 'string' }, { name: 'w', alias: 'w', description: '', type: 'string', required: true }],
          subcommands: [{ name: 'c', description: '', handler: handler(['a', 'b', 'c']) }] }] },
      { name: 'd', description: '', handler: handler(['d']), options: [{ name: 'r', alias: 'r', description: '', type: 'string', required: true }] },
    ],
  });
  const out: string[] = [];
  for (const argv of lines) {
    seen = null;
    const r = await cli.run(argv);
    if (seen) {
      const s = seen as { path: string[]; opts: Record<string, unknown>; args: string[] };
      const opts = 'voxyrw'.split('').filter((k) => s.opts[k] !== undefined && s.opts[k] !== false).map((k) => `${k}=${s.opts[k]}`);
      out.push(`${r.exitCode} ${s.path.join('.')} [${opts.join(',')}] [${s.args.join(',')}]`);
    } else out.push(r.exitCode === 0 ? 'help' : r.exitCode === 2 ? 'usage' : `? ${r.exitCode} ${r.error}`);
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
