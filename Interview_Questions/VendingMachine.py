"""
# Objective: Design a Vending Machine

1. Funtional Requirements:

1) User should be able to select products.
2) System supports multiple products and quantites. 
3) system should dispense the product and return change if necessary
4) User can insert coins. The machine verifies that the inserted amount is sufficient for the selected product.
5) System should keep track of inventory.
6) System should display error when product out of stock/insufficien cash
7) System should support other payment options as well  -  — future extension
8) Machine should refund the inserted amount if dispensing fails.

2. Non - Funtional Requirements:
1) Concurrency - Multiple requests may happen concurrently, but inventory and payment state must remain consistent.
2) Data consistency -- a successful purchase should correctly update inventory and payment/change state.
3) Purchase/payment operation should be atomic.

3. Identigy core entities

Product
    - product_id
    - product_name
    - price
    
Coins (Enum)
    - 1,2,5,10
    
Inventory
    - products = {}
    - stock = {}
    
    - add_item(self,product, quantity)
    - remove_item(product_id, quantity)
    - get_item(product_id)
    - check_product_available(product_id)
    - get_quantity(product_id)
    - get_price(product_id)
    - reserve_stock(product_id)
    - confirm_sale(product_id)
    - release_stock(product_id)
    
VendingMachine
    - machine_state = IDLE
    - inventory
    - selected_product
    - transaction
    - product_dispenser
    - change_dispenser
    
    - add_item()
    - select_item()
    - insert_coin()
    - dispense_product()
    - dispense_change()
    - refund()
    - reset()
    
VendingMachineState
    - select_item(), insert_coin(), dispense_item()
    - IdleState()
    - ItemSelectedState()
    - HasMoneyInsetedState()
    - DispenseItemState()
    
Transaction
    - transaction_id
    - total_amount
    - product_id
    - product_price
    - change_due
    - status
    
ProductDispenser
    - product
    - dispense_item()

ChangeDispenser
    - dispense_change()
    
Relationship:

VendingMachine -has-a-> Inventory  				(Composition)
VendingMachine -has-a-> VendingMachineState		(Composition)
Inventory -has-a--> products					(Association)
VendingMachine -uses-> coins
VendingMachine -uses-> ProductDispenser
VendingMachine -uses-> ChangeDispenser
VendingMachine -maintains-> transaction

"""

from enum import Enum,auto
from abc import ABC, abstractmethod

class Product:
    def __init__(self, product_id, product_name, price):
        self.product_id = product_id
        self.product_name = product_name
        self.price = price
        
class TransactionStatus(Enum):
    PENDING = auto()
    SUCCESS = auto()
    REFUNDED = auto()
    
    
class Coins(Enum):
    ONE = 1
    TWO = 2
    FIVE = 5
    TEN = 10
    
class Inventory:
    def __init__(self):
        self.products = {}
        
    def check_product_available(self,product_id):
        return product_id in self.products and self.products[product_id]["quantity"] > 0
    
    def add_item(self, product, quantity):
        product_id = product.product_id
        
        if product_id in self.products:
            self.products[product_id]["quantity"] += quantity
        else:
            self.products[product_id] = {"product" : product, "quantity": quantity}
        
        
    def remove_item(self, product_id, quantity):

        if not self.check_product_available(product_id):
            return False
            
        if quantity <= 0 or quantity > self.get_quantity(product_id):
            return False
            
        self.products[product_id]["quantity"] -= quantity
        return True
        
    def get_item(self, product_id):
        return self.products.get(product_id)
        
    def get_quantity(self, product_id):
        item = self.products.get(product_id)
        return item["quantity"] if item else 0
        
    def reserve_stock(self, product_id, quantity):
        if quantity<=0 or quantity > self.get_quantity(product_id):
            return False
            
        if not self.check_product_available(product_id):
            return False
            
        item = self.products[product_id]
        item["quantity"] -= quantity
        return True
    
    def release_stock(self, product_id, quantity):
        if quantity<=0 or product_id not in self.products:
            return False
        item = self.products[product_id] 
        item["quantity"]+= quantity
        return True
        
class Transaction:
    def __init__(self, transaction_id, product_id, product_price, quantity):
        self.transaction_id = transaction_id
        self.amount_paid = 0
        self.product_id = product_id
        self.status = TransactionStatus.PENDING
        self.product_price = product_price
        self.change_due = 0
        self.quantity = quantity
        
    def add_coin(self, coin):
        self.amount_paid += coin
        return self.amount_paid
    
    def has_sufficient_amount(self):
        return self.amount_paid >= self.product_price
        
    def calculate_change(self):
        self.change_due = self.amount_paid - self.product_price
        return self.change_due
        
    def update_status(self,status):
        self.status = status
        
class ProductDispenser:
    def dispense_item(self, item):
        return True

class ChangeDispenser:
    def dispense_change(self, amount):
        return True

class VendingMachine:
    def __init__(self, inventory: Inventory, product_dispenser: ProductDispenser, change_dispenser: ChangeDispenser):
        self.transaction = None
        self.inventory = inventory
        self.product_dispenser = product_dispenser
        self.change_dispenser = change_dispenser
        self.selected_product = None
        self.machine_state  = IdleState(self)

    def select_item(self, product_id, quantity):
        return self.machine_state.select_item(product_id, quantity)

    def insert_coin(self, coin):
        return self.machine_state.insert_coin(coin)

    def dispense_item(self):
        return self.machine_state.dispense_item()

class VendingMachineState(ABC):
    def __init__(self, vending_machine):
        self.vending_machine = vending_machine
        
    @abstractmethod
    def select_item(self, product_id, quantity):
        pass
        
    @abstractmethod
    def insert_coin(self,coin):
        pass
        
    @abstractmethod
    def dispense_item(self):
        pass
        
class IdleState(VendingMachineState):
    def select_item(self, product_id, quantity):
        product = self.vending_machine.inventory.get_item(product_id)
        if not product:
            print("OUT OF STOCK")
            return False

        stock_available =self.vending_machine.inventory.reserve_stock(product_id, quantity)
        if not stock_available:
            print("Requested quantity unavailable")
            return False
        
        product = product["product"]
        total_price = product.price * quantity
    
        self.vending_machine.selected_product = product
        self.vending_machine.machine_state = ItemSelectedState(self.vending_machine)
        print(f"Item selected {product.product_name}")
        
        self.vending_machine.transaction = Transaction(1, product_id, total_price, quantity)
        return True
    
    def insert_coin(self,coin):
        print("Please select an item before inserting money")
        return False

    def dispense_item(self):
        print("No item selected")
        return False

class ItemSelectedState(VendingMachineState):

    def select_item(self, product_id, quantity):
        print("Item already selected. Please insert coin")
        return False
  
    def insert_coin(self,coin):
        
        amount = self.vending_machine.transaction.add_coin(coin.value)

        print(f"Inserted coin: Rs.{coin.value}")
        print(f"Total amount inserted: Rs.{amount}")

        self.vending_machine.machine_state = MoneyInsertedState(self.vending_machine)
        return True

    def dispense_item(self):
        print("Please insert coins to dispense an item")
        return False

class MoneyInsertedState(VendingMachineState):

    def select_item(self, product_id, quantity):
        print("Item already selected. Please complete")
        return False
    
    def insert_coin(self, coin):
        amount = self.vending_machine.transaction.add_coin(coin.value)

        print(f"Inserted coin: Rs.{coin.value}")
        print(f"Total amount inserted: Rs.{amount}")

        sufficient_amount = self.vending_machine.transaction.has_sufficient_amount()

        if sufficient_amount:
            print("Sufficient amount received!")
            # self.vending_machine.machine_state = DispensingState(self.vending_machine)

        else:
            remaining = self.vending_machine.transaction.product_price - amount
            print(f"Remaining amount: Rs.{remaining}")

        return True	      
    
    def dispense_item(self):
        sufficient_amount = self.vending_machine.transaction.has_sufficient_amount()
        if sufficient_amount:
            self.vending_machine.machine_state = DispensingState(self.vending_machine)
            return self.vending_machine.machine_state.dispense_item()
        
        print("Insufficient amount. Please insert more coins")
        return False      

class DispensingState(VendingMachineState):

    def select_item(self, product_id, quantity):
        print("Currently dispensing item. Please wait")
        return False
  
    def insert_coin(self,coin):
        print("Currently dispensing item. Please wait")
        return False

    def dispense_item(self):
        product = self.vending_machine.selected_product
        change = self.vending_machine.transaction.calculate_change()

        success= self.vending_machine.product_dispenser.dispense_item(product)
        
        if success:
            self.vending_machine.change_dispenser.dispense_change(change)
            self.vending_machine.transaction.update_status(TransactionStatus.SUCCESS)
            print(f"Dispensing item {product.product_name}")
            print(f"Change due: {change}")
        else:
            print("Dispensing failed")
            self.vending_machine.inventory.release_stock(product.product_id, self.vending_machine.transaction.quantity)
            print(f"Refunding Rs{self.vending_machine.transaction.amount_paid}")
            self.vending_machine.transaction.update_status(TransactionStatus.REFUNDED)

        self.vending_machine.selected_product = None
        self.vending_machine.transaction = None
        self.vending_machine.machine_state = IdleState(self.vending_machine)

        return success
                


if __name__ == "__main__":
    inventory = Inventory()
    vending_machine = VendingMachine(inventory, ProductDispenser(), ChangeDispenser())
    inventory.add_item(Product("P01", "Coke", 20), 5)
    inventory.add_item(Product("I1", "Icecream", 30), 2)

    print("\n--- Step 1: Select an item ---")
    vending_machine.select_item("P01", 2)

    print("\n--- Step 2: Insert coins---")
    vending_machine.insert_coin(Coins.TEN)
    vending_machine.insert_coin(Coins.TEN)
    vending_machine.insert_coin(Coins.TEN)
    vending_machine.insert_coin(Coins.TEN)

    print("\n--- Step 3: Dispense item ---")
    vending_machine.dispense_item()

    print("\n--- Step 4: Select another item ---")
    vending_machine.select_item("I1",1)

    vending_machine.insert_coin(Coins.TEN)
    vending_machine.insert_coin(Coins.TEN)
    vending_machine.insert_coin(Coins.FIVE)
    vending_machine.insert_coin(Coins.FIVE)
    vending_machine.insert_coin(Coins.FIVE)

    vending_machine.dispense_item()