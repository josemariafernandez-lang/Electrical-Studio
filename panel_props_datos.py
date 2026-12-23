"""Constantes y ayudas compartidas por los paneles de propiedades."""


# Campos de la lista de elementos con cuadro de varias líneas y su alto (en líneas).
BOM_MULTILINE = {"comment": 3, "maker": 2, "ref": 2, "desc": 3}


# Componentes sin características ni datos de la lista de elementos (no son piezas).
NO_ELEMENT_DATA = ("GND", "CONN_IN", "CONN_OUT")


class _TextVar:
    """Hace que un cuadro de texto de varias líneas se lea y escriba como una variable de tkinter."""

    def __init__(self, text):
        self.text = text

    def get(self):
        return self.text.get("1.0", "end-1c")

    def set(self, value):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
