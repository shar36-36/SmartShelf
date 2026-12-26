
from cart.cart_logic import ShoppingCart

# Customer 1
customer1 = ShoppingCart()
customer1.add_product("maggi")

print("CUSTOMER 1")
print("Session ID:", customer1.session_id)
print("Cart:", customer1.items)

# Start Customer 2's session
customer1.start_new_session()

print("\nCUSTOMER 2")
print("New Session ID:", customer1.session_id)
print("Cart:", customer1.items)
