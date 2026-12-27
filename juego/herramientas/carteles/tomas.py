"""Registro de escenas (cada modulo esc_*.py agrega las suyas con @toma)."""
ESCENAS = {}
def toma(f): ESCENAS[f.__name__] = f; return f
