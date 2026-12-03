"""
# Objective: Design a Tic Tac Toe game. The system should allow two players to play against each other on a 3x3 board. Players take turns marking cells, and the system should determine when someone wins or the game ends in a draw.

Step 1: Functional Requirements

1. The system should support two players playing Tic Tac Toe.
2. Each player should be assigned a unique symbol (X or O).
3. The system should support a configurable N x N board.
4. Players should take turns placing their symbols on the board.
5. The system should validate player moves:
    - Coordinates should be within board boundaries.
    - A player cannot place a symbol in an occupied cell.
    - Only valid symbols should be accepted.
6. The system should display the current board state.
7. The system should identify a winner by checking:
    - Rows
    - Columns
    - Primary diagonal
    - Secondary diagonal
8. The system should identify when the board is full and declare a draw if nobody wins.
9. The system should prevent further moves once the game ends.
10. The system should support restarting a game by creating a new Game instance.

Step 2: Non - Functional Requirements
1. Maintainability: Keep responsibilities separated across classes.
2. Extensibility: Support different board sizes and future features.
3. Reliability: Handle invalid moves gracefully.
4. Reusability: Make Player and Board independently reusable.
5. Performance: Ensure efficient board operations and winner detection.
6. Usability: Display the board and meaningful game messages.
7.Readability: Follow clean coding practices and meaningful naming conventions.

Step 3: Identify core entities

Player
    - player_id
    - player_name
    - symbol

Board
    - grid[][]
    - size

    - is_cell_empty(row,col)
    - place_symbol(row,col,symbol) -> bool
    - is_board_full()
    - check_winner(symbol) -> bool

Game
    - current_player
    - game_status
    - board
    - players

    - play()
    - switch_turn()
    - end_game()


Step 4: Identify Relationship
Game -- has-a --> player (aggregation)  -- Players can exist independently.
Game -- has-a --> board (composition)   -- Board belongs to the Game lifecycle.

Step 5: Coding

"""

from enum import Enum, auto


class GameStatus(Enum):
    IN_PROGRESS = auto()
    FINISHED = auto()


class Player:
    def __init__(self, player_id: int, player_name: str, symbol: str):
        self.player_id = player_id
        self.player_name = player_name
        self.symbol = symbol


class Board:
    def __init__(self, size):
        if type(size) is not int or size <= 0:
            raise ValueError("Invalid board size")

        self.grid = [[None for _ in range(size)] for _ in range(size)]
        self.size = size

    def is_cell_empty(self, row, col):
        if row < 0 or row >= self.size or col < 0 or col >= self.size:
            return False

        if self.grid[row][col] is not None:
            return False

        return True

    def place_symbol(self, row, col, symbol):
        if symbol != "X" and symbol != "O":
            raise ValueError("Invalid Symbol")

        is_cell_empty = self.is_cell_empty(row, col)

        if not is_cell_empty:
            return False

        self.grid[row][col] = symbol
        return True

    def is_board_full(self):
        for row in range(self.size):
            for col in range(self.size):
                if self.grid[row][col] is None:
                    return False
        return True

    def check_winner(self, symbol):
        # Row check
        for row in self.grid:
            if all(cell == symbol for cell in row):
                return True

        # Column check
        for col in range(self.size):
            if all(self.grid[row][col] == symbol for row in range(self.size)):
                return True

        # Diagonal checks
        if all(self.grid[i][i] == symbol for i in range(self.size)) or all(
            self.grid[i][self.size - 1 - i] == symbol for i in range(self.size)
        ):
            return True

        return False

    def __str__(self):
        rows = []
        for idx, row in enumerate(self.grid):
            cells = [str(cell) if cell is not None else " " for cell in row]
            row_str = " | ".join(cells)
            rows.append(row_str)

            if idx < self.size - 1:
                rows.append("-" * (self.size * 4 - 1))

        return "\n".join(rows)


class Game:
    def __init__(self, players: list[Player], board: Board):

        if len(players) != 2:
            raise ValueError("Invalid number of players.")

        if any(player.symbol not in ("X", "O") for player in players):
            raise ValueError("Invalid player symbol.")

        if players[0].symbol == players[1].symbol:
            raise ValueError("Players must have different symbols.")

        self.players = players
        self.board = board
        self.current_player_idx = 0
        self.game_status = GameStatus.IN_PROGRESS

    def get_player_move(self):
        while True:
            try:
                row = int(input("Enter row: "))
                col = int(input("Enter col: "))
                return (row, col)

            except ValueError:
                print("Invalid Input, please enter integer coordinates")

    def play(self):
        while self.game_status == GameStatus.IN_PROGRESS:
            current_player = self.players[self.current_player_idx]
            curr_player_symbol = current_player.symbol

            print(
                f"Player {self.current_player_idx+1}'s turn placing {curr_player_symbol}"
            )

            row, col = self.get_player_move()

            success = self.board.place_symbol(row, col, curr_player_symbol)

            if not success:
                print("Invalid move. Please try again!!")
                continue

            print(self.board)

            if self.board.check_winner(curr_player_symbol):
                print(f"Player {self.current_player_idx+1} won!!!")
                self.end_game()
                break

            if self.board.is_board_full():
                print("Game over! It's a Draw")
                self.end_game()
                break

            self.switch_turn()

    def switch_turn(self):
        self.current_player_idx = (self.current_player_idx + 1) % len(self.players)

    def end_game(self):
        self.game_status = GameStatus.FINISHED


if __name__ == "__main__":
    player1 = Player(1, "Sanjana", "X")
    player2 = Player(2, "Robot", "O")

    board = Board(3)
    game = Game([player1, player2], board)
    game.play()
