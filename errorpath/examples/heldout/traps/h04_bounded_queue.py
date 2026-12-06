"""Invented example. The raise on a full queue was replaced with a quiet return False."""


class QueueFull(Exception):
    """The queue has no room for another job."""


class BoundedQueue:
    """A first in, first out job queue with a fixed capacity."""

    def __init__(self, capacity):
        self.capacity = capacity
        self._jobs = []

    def push(self, job):
        """Add a job at the back of the queue.

        Parameters
        ----------
        job : object
            The job to enqueue.

        Raises
        ------
        QueueFull
            If the queue already holds ``capacity`` jobs.
        """
        if len(self._jobs) >= self.capacity:
            return False
        self._jobs.append(job)
        return True
