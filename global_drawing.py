# global_drawing.py

class GlobalDrawing:
    def __init__(self):
        self.drawing = None
        self.processes = []

    def set(self, drawing) -> None:
        if self.drawing is not None:
            raise ValueError("Global drawing has already been set")
        self.drawing = drawing

    def store_process(self, process) -> None:
        if self.drawing is None:
            raise ValueError("Global drawing is not set")
        self.processes.append(process)

    def release_processes(self, through=None):
        if self.drawing is None:
            raise ValueError("Global drawing is not set")
        # Explicit additions (d += process) also draw earlier dependencies.
        stop = len(self.processes) if through is None else self.processes.index(through) + 1
        pending, self.processes = self.processes[:stop], self.processes[stop:]
        for process in pending:
            self.drawing._plot_process(process)

    def release_drawing(self, *, render=True):
        try:
            if render:
                self.release_processes()
            return self.drawing
        finally:
            self.drawing = None
            self.processes = []

    def last_point(self):
        if self.drawing is None:
            raise ValueError("Global drawing is not set")
        if not self.processes:
            return self.drawing.last_point
        return self.processes[-1].end
        

class GlobalDrawingSingleton:
    instance = None

    def __new__(cls):
        if cls.instance is None:
            cls.instance = GlobalDrawing()
        return cls.instance


GLOBAL_DRAWING = GlobalDrawingSingleton()

