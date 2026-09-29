"""
================================================================================
LLD: Zomato — Food Ordering System
================================================================================

1. Clarifying Questions
- Can we take order from multiple restaurants?
→ No. One order is associated with one restaurant.

- Do we need to do order tracking?
→ Yes. The customer should be able to see the current order status, e.g. PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED.

- Does payment require real integrations?
→ No. We only need to model a simple payment flow using UPI or CARD. No real payment gateway is required.

- Can a customer have multiple saved delivery addresses, or do we only need to support one address for this interview?
→ One delivery address per customer

2. Functional Requirements

- Customer should be able to browse restaurtants, view menu and place an order, track order status.
- System should handle order tracking and status updates. (Full lifecyle)
- Multiple payment methods should be supported (UPI, CARD).
- Restaurant should be able to manage their menu, prices and availabilty.
- Delivery agent should be able to accept and fulfill orders.

3. Non - Functional Requirements

- Thread safety: The system should safely handle concurrent operations and maintain data consistency.

4. Identify core entities

Customer
    - customer_id
    - customer_name
    - address

Restaurant
    - restaurant_id
    - restaurant_name
    - restaurant_location
    - menu

    + accept_order(order)
    + reject_order(order)

MenuItem  --> MenuItem represents ONE food item.
    - item_id
    - item_name
    - price
    - available

    + get_price()
    + is_available()
    + update_price()
    + update_availability()

Menu  --> Menu is responsible for managing MenuItems.
    - items=[]

    + add_item(item)
    + get_item(item_id)

Order
    - order_id
    - customer
    - restaurant
    - items
    - status
    - delivery_agent
    - payment
    - observers=[]

    + cancel()
    + update_status(new_status)
    + add_observer(observer)
    + notify_observers()

OrderItem
    - item_id
    - item_name
    - unit_price
    - quantity

MenuItem = what the restaurant is selling now
OrderItem = what the customer bought at that point in time


NOTE:
Order owns its life cycle/status.
update_status() should validate allowed state transitions.

Example:

    PENDING → CONFIRMED
    PENDING → CANCELLED
    CONFIRMED → PREPARING
    PREPARING → READY_FOR_PICKUP
    READY_FOR_PICKUP → OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY → DELIVERED

For this interview, a simple transition map is enough.
State Pattern is NOT required because it would add unnecessary complexity.

Observer --> Used for reacting to Order status changes.
    + update(order)

Potential observers:
    - Customer
    - DeliveryAgent

Flow:

    Order.update_status()
            ↓
       status changes
            ↓
      notify_observers()
            ↓
       interested parties

IMPORTANT:
Observer does NOT change the order status.
Order changes its own status and Observer reacts to the change.

OrderStatus
    - PENDING/ CONFIRMED/ CANCELLED/ OUT_FOR_DELIVERY/ PREPARING/ READY_FOR_PICKUP, DELIVERED

FoodService     - orchestrator/manager
    + register_customer()
    + register_restaurant()
    + register_delivery_agent()
    + get_menu()
    + search_restaurant()
    + place_order()
    + accept_order()
    + reject_order()
    + make_payment()
    + assign_delivery()

DeliveryAgent
    - agent_id
    - agent_name
    - agent_location
    - is_available

    + set_available()
    + is_agent_available()
    + update(order)

RestaurantSearchStrategy
    + search(restaurants)

Implementations:
    - SearchRestaurantByMenuItem
    - SearchRestaurantByDistance

DeliveryAgentStrategy
    + find_agent(order, agents)

Implementation:
    - NearestDeliveryAgentStrategy

Payment
    - payment_id
    - payment_method
    - payment_status

    + pay(order)

5. Identify relationship

Customer --places--> order (1:M)
Customer --views--> menu

Order --has-a--> List[OrderItem]
Order --has-a--> Payment (1:1)
Order --has-a--> DeliveryAgent (0..1)

Restaurant--owns-->menu
Order --owns--> OrderItems

menu --has-many-->menuitems

-------------------------------------------------
Patterns identified for this problem:
---------------------------------------------------

Strategy
    → Restaurant search

Strategy
    → Delivery assignment

Observer
    → Order status change notifications

FoodService
    → Orchestrator/service

Payment
    → Simple Payment class with PaymentMethod enum
      (UPI / CARD)

-------------------------------------------------
Main Flow
-------------------------------------------------

Register Customer
        ↓
Register Restaurant
        ↓
View/Search Restaurant
        ↓
View Menu
        ↓
Place Order
        ↓
Payment
        ↓
Restaurant accepts/rejects
        ↓
PREPARING
        ↓
READY_TO_PICKUP
        ↓
Find nearest available delivery agent
        ↓
Assign agent + mark unavailable
        ↓
OUT_FOR_DELIVERY
        ↓
DELIVERED



6. coding
"""

from abc import ABC, abstractmethod
from enum import Enum, auto
import threading


class OrderStatus(Enum):
    PENDING = auto()
    CONFIRMED = auto()
    PREPARING = auto()
    READY_TO_PICKUP = auto()
    OUT_FOR_DELIVERY = auto()
    DELIVERED = auto()
    CANCELLED = auto()


class PaymentMethod(Enum):
    UPI = auto()
    CARD = auto()


class PaymentStatus(Enum):
    SUCCESS = auto()
    PENDING = auto()
    FAILED = auto()
    REFUNDED = auto()


class MenuItem:
    def __init__(self, item_id, item_name, price):
        self.item_id = item_id
        self.item_name = item_name
        self.price = price
        self.available = True

    def set_available(self, available):
        self.available = available

    def get_price(self):
        return self.price

    def is_available(self):
        return self.available

    def update_price(self, price):
        self.price = price

    def update_available(self, available):
        self.available = available


class Menu:
    def __init__(self):
        self.items = {}

    def add_item(self, item: MenuItem):
        self.items[item.item_id] = item

    def get_item(self, item_id):
        return self.items.get(item_id, None)


class OrderItem:
    def __init__(self, item_id, item_name, unit_price, quantity):
        self.item_id = item_id
        self.item_name = item_name
        self.unit_price = unit_price
        self.quantity = quantity


class Order:
    ORDER_STATUS_MAP = {
        OrderStatus.PENDING: {OrderStatus.CANCELLED, OrderStatus.CONFIRMED},
        OrderStatus.CONFIRMED: {OrderStatus.PREPARING},
        OrderStatus.PREPARING: {OrderStatus.READY_TO_PICKUP},
        OrderStatus.READY_TO_PICKUP: {OrderStatus.OUT_FOR_DELIVERY},
        OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED},
        OrderStatus.CANCELLED: set(),
        OrderStatus.DELIVERED: set(),
    }

    def __init__(self, order_id, customer, restaurant, items: list[OrderItem]):
        self.order_id = order_id
        self.customer = customer
        self.restaurant = restaurant
        self.items = items
        self.status = OrderStatus.PENDING
        self.observers = []
        self.delivery_agent = None
        self.payment = None

    def update_status(self, new_status):
        allowed_status = self.ORDER_STATUS_MAP[self.status]

        if new_status in allowed_status:
            self.status = new_status
            self.notify_observers()

        else:
            raise ValueError(f"Invalid transition: {self.status} -> {new_status}")

    def cancel(self):
        self.update_status(OrderStatus.CANCELLED)

    def add_observer(self, observer):
        self.observers.append(observer)

    def notify_observers(self):
        for observer in self.observers:
            observer.update(self)

    def get_total(self):
        return sum(item.unit_price * item.quantity for item in self.items)


class Customer:
    def __init__(self, customer_id, customer_name, address):
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.address = address
        self.orders = []

    def update(self, order):
        print(f"Order {order.order_id} updated to {order.status.name}")


class DeliveryAgent:
    def __init__(self, agent_name, agent_id, agent_location):
        self.agent_name = agent_name
        self.agent_id = agent_id
        self.agent_location = agent_location
        self.is_available = True

    def set_available(self, available):
        self.is_available = available

    def is_agent_available(self):
        return self.is_available

    def update(self, order):
        print(f"Order {order.order_id} updated to {order.status.name}")

    def mark_delivered(self, order):
        order.update_status(OrderStatus.DELIVERED)
        self.set_available(True)


class DeliveryAgentStrategy(ABC):
    @abstractmethod
    def find_agent(self, order: Order, agents: list[DeliveryAgent]):
        pass


class NearestDeliveryAgentStrategy(DeliveryAgentStrategy):

    def calculate_distance(self, restaurant_location, agent_location):
        x1, y1 = restaurant_location
        x2, y2 = agent_location

        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5

    def find_agent(self, order: Order, agents: list[DeliveryAgent]):
        restaurant_location = order.restaurant.restaurant_location

        available_agents = []

        for agent in agents:
            if agent.is_agent_available():
                available_agents.append(agent)

        if not available_agents:
            return None

        nearest_agent = None
        min_distance = float("inf")

        for agent in available_agents:
            distance = self.calculate_distance(
                restaurant_location, agent.agent_location
            )

            if distance < min_distance:
                nearest_agent = agent
                min_distance = distance

        return nearest_agent


class Restaurant:
    def __init__(self, restaurant_id, restaurant_name, restaurant_location, menu: Menu):
        self.restaurant_id = restaurant_id
        self.restaurant_name = restaurant_name
        self.restaurant_location = restaurant_location
        self.menu = menu

    def add_to_menu(self, item):
        self.menu.add_item(item)

    def accept_order(self, order: Order):
        if order.payment is None:
            print(f"Payment for {order.order_id} is not done")

        elif order.payment.payment_status == PaymentStatus.SUCCESS:
            order.update_status(OrderStatus.CONFIRMED)

        else:
            print(f"Payment for {order.order_id} is not successful")

    def reject_order(self, order: Order):
        order.update_status(OrderStatus.CANCELLED)

    def start_preparing(self, order):
        order.update_status(OrderStatus.PREPARING)

    def mark_order_ready(self, order):
        order.update_status(OrderStatus.READY_TO_PICKUP)


class RestaurantSearchStrategy(ABC):
    @abstractmethod
    def search(self, restaurants: list[Restaurant]):
        pass


class SearchRestaurantByMenuItem(RestaurantSearchStrategy):

    def __init__(self, item_name):
        self.item_name = item_name

    def search(self, restaurants: list[Restaurant]):
        result = []
        for restaurant in restaurants:
            for item in restaurant.menu.items.values():
                if self.item_name.lower() in item.item_name.lower():
                    result.append(restaurant)
                    break

        return result


class SearchRestaurantByDistance(RestaurantSearchStrategy):
    def __init__(self, user_location, max_distance):
        self.user_location = user_location
        self.max_distance = max_distance

    def calculate_distance(self, user_location, restaurant_location):
        x1, y1 = user_location
        x2, y2 = restaurant_location

        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5

    def search(self, restaurants: list[Restaurant]):
        result = []
        for r in restaurants:
            distance = self.calculate_distance(
                self.user_location, r.restaurant_location
            )
            if distance <= self.max_distance:
                result.append(r)

        return result


class Payment:
    def __init__(self, payment_id, payment_method: PaymentMethod):
        self.payment_id = payment_id
        self.payment_method = payment_method
        self.payment_status = PaymentStatus.PENDING

    def pay(self, order: Order):
        total = order.get_total()

        print(f"Paid {total} using {self.payment_method.name}")
        self.payment_status = PaymentStatus.SUCCESS

    def refund(self):
        if self.payment_status != PaymentStatus.SUCCESS:
            raise ValueError("Only successful payments can be refunded")
        self.payment_status = PaymentStatus.REFUNDED


class FoodService:
    def __init__(self, delivery_agent_strategy: DeliveryAgentStrategy):
        self.delivery_agent_strategy = delivery_agent_strategy
        self.customers = {}
        self.orders = {}
        self.delivery_agents = {}
        self.restaurants = {}
        self.next_order_id = 1
        self.lock = threading.Lock()

    def register_customer(self, id, name, address):
        customer = Customer(id, name, address)
        self.customers[customer.customer_id] = customer
        return customer

    def register_restaurant(
        self, restaurant_id, restaurant_name, restaurant_location):
        restaurant = Restaurant(restaurant_id, restaurant_name, restaurant_location, Menu())
        self.restaurants[restaurant.restaurant_id] = restaurant
        return restaurant

    def register_delivery_agent(self, agent_name, agent_id, agent_location):
        agent = DeliveryAgent(agent_name, agent_id, agent_location)
        self.delivery_agents[agent.agent_id] = agent
        return agent

    def get_menu(self, restaurant_id):
        restaurant = self.restaurants.get(restaurant_id)

        if restaurant is None:
            raise ValueError(f"Restaurant {restaurant_id} not found")

        return restaurant.menu

    def search_restaurant(self, strategy: RestaurantSearchStrategy):
        return strategy.search(list(self.restaurants.values()))

    def accept_order(self, order):
        order.restaurant.accept_order(order)

    def reject_order(self, order):
        order.restaurant.reject_order(order)
        if order.payment and order.payment.payment_status == PaymentStatus.SUCCESS:
            order.payment.refund()

    def place_order(self, customer, restaurant, items):
        order_items = []

        for item_id, quantity in items:
            menu_item = restaurant.menu.get_item(item_id)
            if menu_item is None:
                raise ValueError("Item not found")
            if not menu_item.is_available():
                raise ValueError("Item not available")

            order_item = OrderItem(
                menu_item.item_id, menu_item.item_name, menu_item.get_price(), quantity
            )
            order_items.append(order_item)

        order_id = self.next_order_id
        self.next_order_id += 1

        order = Order(order_id, customer, restaurant, order_items)

        customer.orders.append(order)
        order.add_observer(customer)

        self.orders[order_id] = order

        return order

    def make_payment(self, order, payment):
        if order.status == OrderStatus.CANCELLED:
            print(f"Order {order.order_id} is already cancelled, cannot pay")
            return False

        payment.pay(order)
        order.payment = payment
        return True

    def assign_delivery(self, order: Order):
        with self.lock:
            agents = list(self.delivery_agents.values())

            best_agent = self.delivery_agent_strategy.find_agent(order, agents)

            if best_agent is None:
                print(f"No available delivery agents found for order {order.order_id}")
                return None

            best_agent.set_available(False)
            order.delivery_agent = best_agent
            order.update_status(OrderStatus.OUT_FOR_DELIVERY)

            order.add_observer(best_agent)

            return best_agent


if __name__ == "__main__":

    # 1. Setup the system
    service=  FoodService(NearestDeliveryAgentStrategy())

    # 2. Register entities
    sanjana = service.register_customer("C-1", "Sanjana", "Bangalore")

    dominos = service.register_restaurant("R-1", "Dominos", (10,20))
    burgerking = service.register_restaurant("R-2", "Burger king", (15,20))

    # 3. Setup menus
    dominos.add_to_menu(MenuItem("P001", "Veggie Pizza", 300))
    dominos.add_to_menu(MenuItem("P002", "Margherita Pizza", 250))
    burgerking.add_to_menu(MenuItem("B001", "Classic Burger", 150))

    service.register_delivery_agent("Bob","A-1", (20,30))
    service.register_delivery_agent("Alice","A-2", (10,15))

    # 4. Demonstrate Search Functionality
    print("\n--- 1. Searching for Restaurants ---")

    # (A) Search for restaurants near Sanjana
    nearby_search = SearchRestaurantByDistance((11,20),5)
    nearby_restaurants = service.search_restaurant(nearby_search)
    print([r.restaurant_name for r in nearby_restaurants])

    # (B) Search for restaurants that serve 'Pizza'
    menu_search = SearchRestaurantByMenuItem("Pizza")
    pizza_restaurants = service.search_restaurant(menu_search)
    print([r.restaurant_name for r in pizza_restaurants])

    # 5. View/ Browse menu
    print("\n--- 2. Browsing a Menu ---")
    menu = service.get_menu("R-1")
    for item in menu.items.values():
        print(f"{item.item_name}: {item.price}")

    # 6. Sanjana Placing order
    if pizza_restaurants:
        selected_restaurant = pizza_restaurants[0]
        menu = service.get_menu(selected_restaurant.restaurant_id)

        print(f"\n--- Menu for {selected_restaurant.restaurant_name} ---")
        for item in menu.items.values():
            print(f"{item.item_name}: ₹{item.price}")

        selected_item = menu.get_item("P001")

        print(f"\nSanjana is ordering {selected_item.item_id} from {selected_restaurant.restaurant_name}")
        order = service.place_order(sanjana, selected_restaurant, [(selected_item.item_id,2)] )

        for item in order.items:
            print(f"{item.item_name} : price: {item.unit_price}, quantity: {item.quantity}")
        print(f"Total price: Rs{order.get_total()}")

        # 7. make the payment
        print("\n--- 3. Payment ---")
        payment = Payment("PAY-1", PaymentMethod.UPI)
        service.make_payment(order, payment)
        print(f"Payment Status: {payment.payment_status.name}")

        # 8. Restaurant accepts the order
        print("\n--- 4. Restaurant Accepts Order ---")
        service.accept_order(order)

        # 9. Restaurant starts preparing
        print("\n--- 5. Restaurant starts preparing the order ---")
        selected_restaurant.start_preparing(order)
        print(f"Order status: {order.status.name}")

        # 10. Restaurant prepared the order
        print("\n --- 6. Restaurant marks order ready ---")
        selected_restaurant.mark_order_ready(order)
        print(f"Order status: {order.status.name}")

        print("\n--- 7. Assigning delivery agent ---")
        agent = service.assign_delivery(order)
        print(f"Assigned agent: {agent.agent_name}")
        print(f"Order status: {order.status.name}")

        print("\n---8. Delivery completed ---")
        agent.mark_delivered(order)
        print(f"Agent available: {agent.is_agent_available()}")

        

    