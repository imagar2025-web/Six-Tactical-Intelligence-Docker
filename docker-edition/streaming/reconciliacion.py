"""Estado local de reconciliación; solo se confirma tras éxito."""
class ControlReconciliacion:
    def __init__(self) -> None:
        self.firma = None
        self.pendientes = True

    def necesaria(self, firma: tuple) -> bool:
        return self.firma != firma

    def confirmar(self, firma: tuple, pendientes: bool) -> None:
        self.firma = firma
        self.pendientes = pendientes
