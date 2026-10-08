"""
================================================================================
LLD: LRU Cache
================================================================================

Design and implement an LRU Cache.

Step 1: Functional Requirements
- Cache has fixed capacity
LRU Cache supports:
    - get(key)
    - put(key, value)

1) get(key)
- check if key exist or not.
- returns the value associated with the key, and makes that key MRU.
- if it does'nt exists, return None

2) put(key, value)
- Add a new key-value pair.
- If key exists, update the existing node's value and move the same node to MRU position.
- Incase it exceeds the capacity of cache remove the LRU key

Step 2: Non Functional Requirements
- get() should be O(1)
- put() should be O(1)
- thread safe

Step 3: Identify core entities

LRUCache
    - capacity
    - cache = {} (hashmap)
    - head
    - tail

    + get(self,key)
    + put(self, key, val)

    + add(self, node)
    + remove(self,node)

Node
    - key
    - val
    - prev
    - next

Data Structures
---------------
HashMap:
    key -> Node

    Provides O(1) lookup of a key.

Doubly Linked List:
    HEAD <-> LRU <-> ... <-> MRU <-> TAIL

    head.next -> LRU
    tail.prev -> MRU

    Provides O(1) insertion/removal when we already have the Node.

HEAD and TAIL are dummy/sentinel nodes.

Step 4: Identify relationship

LRUCache --has-a--> HashMap
LRUCache --has-a--> Doubly Linked List
LRUCache --owns/manages--> cache operations

Node --has-a--> key/value
Node --knows--> prev/next Node
Node --does-not-know--> LRUCache

Step 5: Coding
"""

import threading


class Node:
    def __init__(self, key, val):
        self.key = key
        self.val = val
        self.next = None
        self.prev = None


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.lock = threading.Lock()

        # Dummy/sentinel nodes
        self.head = Node(0, 0)
        self.tail = Node(0, 0)

        self.head.next = self.tail
        self.tail.prev = self.head

    def add(self, node: Node):
        """
        Add node at the MRU position. Complexity: O(1)

        head == A = B = tail
        add(C) -> head == A = B = C = tail
        """

        prev = self.tail.prev  # B

        prev.next = node
        self.tail.prev = node

        node.prev = prev
        node.next = self.tail

        # head = A = B = C  tail

    def remove(self, node: Node):
        """
        Remove node from the DLL. Complexity: O(1)

        head == A = B = C = tail
        remove(B) -> head == A = C = tail

        """

        prev = node.prev  # A
        nxt = node.next  # C

        prev.next = nxt
        nxt.prev = prev

        # head = A = C  = tail

    def get(self, key):
        """
        Return value and move key to MRU. Complexity: O(1)

        case 1: if key exist -> head = A = B = tail
                cache = {A:(Node, A), B: (Node, B)}
                get(A) -> head = B = A = tail and returns val of A

                Get node from HashMap
                remove the node from the DLL, not remove the key from the cache/HashMap.
                add node at MRU
                return val

        case 2: if key not exist ->head = A = B = tail
                get(C) --> returns None

        """

        with self.lock:
            if key in self.cache:
                node = self.cache[key]
                self.remove(node)
                self.add(node)
                return node.val

            return None

    def put(self, key, val):
        """
        Add/update key and maintain LRU capacity.  Complexity : O(1)

        case 1: if key exist -> head = A = B = tail
            cache = {A:(Node, A), B: (Node, B)}
            put(A) -> head = B = A = tail and update the val of A

            Get existing node from HashMap and Update its value
            remove node from dll
            add the node at MRU

        Case 2: Key does not exist
                Create a new node
                Add node to HashMap
                Add node at MRU position

            If capacity is exceeded:
                Remove LRU node
                Remove LRU key from HashMap
        """

        with self.lock:
            if key in self.cache:
                node = self.cache[key]
                node.val = val

                self.remove(node)
                self.add(node)
                return

            node = Node(key, val)

            self.cache[key] = node
            self.add(node)

            # Evict LRU if capacity is exceeded.

            if len(self.cache) > self.capacity:
                lru = self.head.next
                self.remove(lru)
                del self.cache[lru.key]

    def display(self):
        # Display cache from LRU to MRU.

        curr = self.head.next

        while curr != self.tail:
            print(curr.key, curr.val)
            curr = curr.next


if __name__ == "__main__":
    print("=== Test 1: Update Existing Key ===")

    cache = LRUCache(3)

    cache.put("A", 10)
    cache.put("B", 20)
    cache.put("C", 15)

    cache.put("B", 100)

    print("Expected DLL: A -> C -> B")
    print("Actual DLL:")

    cache.display()

    print("\n=== Test 2: Capacity = 1 ===")

    cache1 = LRUCache(1)

    cache1.put("A", 10)
    cache1.put("B", 20)

    print("Expected DLL: B")
    print("Actual DLL:")

    cache1.display()
