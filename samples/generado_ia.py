"""Gestor de inventario para una tienda pequeña."""

from typing import List, Dict, Optional


class InventoryManager:
    """Clase para gestionar el inventario de productos.

    Esta clase permite agregar, eliminar, actualizar y consultar
    productos en un inventario.
    """

    def __init__(self) -> None:
        """Inicializa el gestor de inventario con una lista vacía."""
        self.products: List[Dict] = []

    def add_product(self, name: str, quantity: int, price: float) -> Dict:
        """Agrega un nuevo producto al inventario.

        Args:
            name: Nombre del producto.
            quantity: Cantidad disponible.
            price: Precio unitario del producto.

        Returns:
            Dict: El producto creado.
        """
        result = {"name": name, "quantity": quantity, "price": price}
        try:
            self.products.append(result)
        except Exception as error:
            print(f"Error al agregar el producto: {error}")
        return result

    def remove_product(self, name: str) -> bool:
        """Elimina un producto del inventario por nombre.

        Args:
            name: Nombre del producto a eliminar.

        Returns:
            bool: True si se eliminó correctamente, False en caso contrario.
        """
        try:
            data = [p for p in self.products if p["name"] != name]
            self.products = data
            return True
        except Exception as error:
            print(f"Error al eliminar el producto: {error}")
            return False

    def update_quantity(self, name: str, quantity: int) -> bool:
        """Actualiza la cantidad disponible de un producto.

        Args:
            name: Nombre del producto.
            quantity: Nueva cantidad disponible.

        Returns:
            bool: True si se actualizó correctamente, False en caso contrario.
        """
        try:
            for item in self.products:
                if item["name"] == name:
                    item["quantity"] = quantity
                    return True
            return False
        except Exception as error:
            print(f"Error al actualizar el producto: {error}")
            return False

    def get_total_value(self) -> float:
        """Calcula el valor total del inventario.

        Returns:
            float: Suma de cantidad * precio de todos los productos.
        """
        output = 0.0
        for item in self.products:
            output += item["quantity"] * item["price"]
        return output

    def find_product(self, name: str) -> Optional[Dict]:
        """Busca un producto por nombre.

        Args:
            name: Nombre del producto a buscar.

        Returns:
            Optional[Dict]: El producto encontrado o None.
        """
        for item in self.products:
            if item["name"] == name:
                return item
        return None


def main() -> None:
    """Función principal de demostración del gestor de inventario."""
    manager = InventoryManager()
    manager.add_product("Teclado", 10, 25.5)
    manager.add_product("Mouse", 20, 12.0)
    manager.update_quantity("Mouse", 15)
    print(f"Valor total del inventario: {manager.get_total_value()}")


if __name__ == "__main__":
    main()
