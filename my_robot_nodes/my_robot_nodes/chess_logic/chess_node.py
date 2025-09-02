#!/usr/bin/env python3

import chess
import chess.engine
from stockfish import Stockfish
import tkinter as tk
from tkinter import messagebox
import threading
import os
import shutil

# ROS2 imports
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from my_robot_interfaces.msg import ChessMove   # import your custom message

class ChessROS2Node(Node):
    def __init__(self):
        super().__init__('chess_moves_publisher')

        # Publisher for ChessMove
        self.move_publisher = self.create_publisher(ChessMove, 'chess_moves/stockfish', 10)

        self.get_logger().info('Chess Moves Publisher Node initialized')

    def publish_move(self, move, captured, name):
        msg = ChessMove()
        msg.move = str(move)
        msg.captured = captured
        msg.name = name
        self.move_publisher.publish(msg)
        self.get_logger().info(f'Published move: {msg.move}, captured: {msg.captured}, name:{msg.name}')

class ChessGUI:
    def __init__(self, root, ros_node=None, stockfish_path=None):
        self.root = root
        self.root.title("Chess Game")
        self.root.geometry("700x500")
        self.ros_node = ros_node
        
        # Initialize chess board
        self.board = chess.Board()
        self.selected_square = None
        self.legal_moves_for_selected = []
        self.game_over = False
        
        # Computer piece names (Black pieces)
        self.piece_names = {
            # Major pieces (back rank)
            chess.A8: "rookA8",      # Rook
            chess.B8: "KnightB8",       # Knight
            chess.C8: "BishopC8",      # Bishop
            chess.D8: "Queen",       # Queen
            chess.E8: "King",  # King
            chess.F8: "BishopF8",    # Bishop
            chess.G8: "KnightG8",        # Knight
            chess.H8: "rookH8",        # Rook
            
            # Pawns (front rank)
            chess.A7: "PawnA7",
            chess.B7: "PawnB7",
            chess.C7: "PawnC7",
            chess.D7: "PawnD7",
            chess.E7: "PawnE7",
            chess.F7: "PawnF7",
            chess.G7: "PawnG7",
            chess.H7: "PawnH7"
        }
        
        # Track piece positions for naming after they move
        self.piece_tracker = {}
        self.initialize_piece_tracker()
        
        # Auto-detect Stockfish if no path provided
        if stockfish_path is None:
            stockfish_path = self.find_stockfish()
        
        if not stockfish_path:
            messagebox.showerror("Error", "Stockfish not found! Install with: sudo apt install stockfish")
            return
        
        print(f"Using Stockfish at: {stockfish_path}")
        
        # Initialize Stockfish engine
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(stockfish_path)
            self.stockfish = Stockfish(path=stockfish_path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not initialize Stockfish: {e}")
            return
        
        # Chess piece Unicode symbols
        self.piece_symbols = {
            'P': '♙', 'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔',
            'p': '♟', 'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚'
        }
        
        self.setup_ui()
        self.update_board()
    
    def initialize_piece_tracker(self):
        """Initialize the piece tracker with starting positions"""
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece and not piece.color:  # Black pieces only
                if square in self.piece_names:
                    self.piece_tracker[square] = self.piece_names[square]
    
    def get_piece_name(self, from_square, piece):
        """Get the name of a piece based on its original position"""
        if piece.color:  # White piece
            return None
            
        # Check if we have a tracked name for this piece
        for square, name in self.piece_tracker.items():
            if square == from_square:
                return name
                
        return None
    
    def update_piece_tracker(self, move):
        """Update piece tracker when a piece moves"""
        # If the piece being moved is tracked, update its position
        if move.from_square in self.piece_tracker:
            name = self.piece_tracker[move.from_square]
            del self.piece_tracker[move.from_square]
            self.piece_tracker[move.to_square] = name
    
    @staticmethod
    def find_stockfish():
        """Auto-detect Stockfish installation on Linux"""
        common_paths = [
            "/usr/bin/stockfish",
            "/usr/local/bin/stockfish", 
            "/usr/games/stockfish",
            "/snap/bin/stockfish",
            "stockfish"  # In PATH
        ]
        
        for path in common_paths:
            if shutil.which(path) or os.path.exists(path):
                return path
        return None
    
    def setup_ui(self):
        """Setup the GUI components"""
        # Main frame
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left side - Chess board
        board_frame = tk.Frame(main_frame)
        board_frame.pack(side=tk.LEFT, padx=(0, 10))
        
        # Create chess board
        self.board_canvas = tk.Canvas(board_frame, width=480, height=480, bg='white')
        self.board_canvas.pack()
        self.board_canvas.bind("<Button-1>", self.on_square_click)
        
        # Right side - Status and history
        control_frame = tk.Frame(main_frame, width=200)
        control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        control_frame.pack_propagate(False)
        
        # Game status
        status_frame = tk.LabelFrame(control_frame, text="Game Status", padx=5, pady=5)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.turn_label = tk.Label(status_frame, text="Turn: White", font=("Arial", 12, "bold"))
        self.turn_label.pack()
        
        self.status_label = tk.Label(status_frame, text="Make your move", font=("Arial", 10))
        self.status_label.pack()
        
        # Move history
        history_frame = tk.LabelFrame(control_frame, text="Move History", padx=5, pady=5)
        history_frame.pack(fill=tk.BOTH, expand=True)
        
        self.history_text = tk.Text(history_frame, width=20, font=("Arial", 9))
        history_scroll = tk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_text.yview)
        self.history_text.configure(yscrollcommand=history_scroll.set)
        
        self.history_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        history_scroll.pack(side=tk.RIGHT, fill=tk.Y)
    
    def draw_board(self):
        """Draw the chess board"""
        self.board_canvas.delete("all")
        square_size = 60
        
        # Draw squares
        for row in range(8):
            for col in range(8):
                x1 = col * square_size
                y1 = row * square_size
                x2 = x1 + square_size
                y2 = y1 + square_size
                
                # Alternate colors
                if (row + col) % 2 == 0:
                    color = '#F0D9B5'  # Light squares
                else:
                    color = '#B58863'  # Dark squares
                
                # Highlight selected square
                square = chess.square(col, 7-row)
                if square == self.selected_square:
                    color = '#FFFF99'  # Yellow highlight
                # Highlight possible moves
                elif square in [move.to_square for move in self.legal_moves_for_selected]:
                    if (row + col) % 2 == 0:
                        color = '#90EE90'  # Light green for light squares
                    else:
                        color = '#228B22'  # Dark green for dark squares
                
                self.board_canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline='black')
                
                # Add coordinate labels
                if col == 0:  # Rank labels
                    self.board_canvas.create_text(x1 + 5, y1 + 10, text=str(8-row), 
                                                font=("Arial", 8), anchor=tk.NW)
                if row == 7:  # File labels
                    self.board_canvas.create_text(x2 - 5, y2 - 5, text=chr(ord('a') + col), 
                                                font=("Arial", 8), anchor=tk.SE)
    
    def draw_pieces(self):
        """Draw pieces on the board"""
        square_size = 60
        
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                col = chess.square_file(square)
                row = 7 - chess.square_rank(square)
                
                x = col * square_size + square_size // 2
                y = row * square_size + square_size // 2
                
                symbol = self.piece_symbols.get(piece.symbol(), piece.symbol())
                self.board_canvas.create_text(x, y, text=symbol, font=("Arial", 32), 
                                            fill='black' if piece.color else 'black')
        
        # Draw move indicators
        self.draw_move_dots()
    
    def draw_move_dots(self):
        """Draw dots on squares where the selected piece can move"""
        if not self.legal_moves_for_selected:
            return
        
        square_size = 60
        
        for move in self.legal_moves_for_selected:
            target_square = move.to_square
            col = chess.square_file(target_square)
            row = 7 - chess.square_rank(target_square)
            
            x = col * square_size + square_size // 2
            y = row * square_size + square_size // 2
            
            # Check if there's a piece on the target square (capture)
            target_piece = self.board.piece_at(target_square)
            
            if target_piece:
                # Draw a ring around enemy pieces (captures)
                self.board_canvas.create_oval(x-25, y-25, x+25, y+25, 
                                            outline='red', width=3, fill='')
            else:
                # Draw a dot on empty squares
                self.board_canvas.create_oval(x-8, y-8, x+8, y+8, 
                                            fill='green', outline='darkgreen', width=2)
    
    def update_board(self):
        """Update the visual board"""
        self.draw_board()
        self.draw_pieces()
        
        # Update turn label
        turn = "White" if self.board.turn else "Black"
        self.turn_label.config(text=f"Turn: {turn}")
        
        # Update status
        if self.board.is_game_over():
            self.game_over = True
            result = self.board.result()
            
            # Determine the type of game end and show appropriate message
            if self.board.is_checkmate():
                if result == "1-0":
                    self.status_label.config(text="Checkmate! White wins!")
                    messagebox.showinfo("Game Over", "Checkmate! You win!")
                else:
                    self.status_label.config(text="Checkmate! Black wins!")
                    messagebox.showinfo("Game Over", "Checkmate! Computer wins!")
            elif self.board.is_stalemate():
                self.status_label.config(text="Stalemate - Draw!")
                messagebox.showinfo("Game Over", "Stalemate! The game is a draw.")
            elif self.board.is_insufficient_material():
                self.status_label.config(text="Draw - Insufficient material!")
                messagebox.showinfo("Game Over", "Draw due to insufficient material!")
            elif self.board.is_seventyfive_moves():
                self.status_label.config(text="Draw - 75 move rule!")
                messagebox.showinfo("Game Over", "Draw due to 75 move rule!")
            elif self.board.is_fivefold_repetition():
                self.status_label.config(text="Draw - Repetition!")
                messagebox.showinfo("Game Over", "Draw due to fivefold repetition!")
            else:
                self.status_label.config(text="Game Over - Draw!")
                messagebox.showinfo("Game Over", "The game ended in a draw!")
        else:
            if self.board.turn:  # White's turn
                self.status_label.config(text="Your move")
            else:
                self.status_label.config(text="Computer thinking...")
    
    def on_square_click(self, event):
        """Handle square clicks"""
        if self.game_over or not self.board.turn:  # Only allow moves on white's turn
            return
        
        square_size = 60
        col = event.x // square_size
        row = event.y // square_size
        
        if 0 <= col < 8 and 0 <= row < 8:
            square = chess.square(col, 7-row)
            
            if self.selected_square is None:
                # Select a square
                piece = self.board.piece_at(square)
                if piece and piece.color == self.board.turn:
                    self.selected_square = square
                    # Get legal moves for this piece
                    self.legal_moves_for_selected = [
                        move for move in self.board.legal_moves 
                        if move.from_square == square
                    ]
                    self.update_board()
            else:
                # Try to make a move
                move = chess.Move(self.selected_square, square)
                
                # Check for promotion
                piece = self.board.piece_at(self.selected_square)
                if (piece and piece.piece_type == chess.PAWN and 
                    chess.square_rank(square) in [0, 7]):
                    move.promotion = chess.QUEEN  # Auto-promote to queen
                
                if move in self.board.legal_moves:
                    self.make_move(move)
                
                self.selected_square = None
                self.legal_moves_for_selected = []
                self.update_board()
    
    def make_move(self, move):
        """Make a move on the board"""
        # Check if this is a capture before making the move
        is_capture = self.board.is_capture(move)
        captured_piece = None
        if is_capture:
            captured_piece = self.board.piece_at(move.to_square)
        
        # Print move information for human moves (optional)
        if self.board.turn:  # White (human) move
            print(f"Human Move: {str(move)}")
            if is_capture and captured_piece:
                piece_names = {
                    chess.PAWN: "Pawn", chess.ROOK: "Rook", chess.KNIGHT: "Knight",
                    chess.BISHOP: "Bishop", chess.QUEEN: "Queen", chess.KING: "King"
                }
                piece_name = piece_names.get(captured_piece.piece_type, "Piece")
                piece_color = "White" if captured_piece.color else "Black"
                square_name = chess.square_name(move.to_square)
                print(f"Captured {piece_color} {piece_name} on {square_name}")
        
        # Add move to history
        move_text = self.board.san(move)
        
        if self.board.turn:  # White move
            self.history_text.insert(tk.END, f"{self.board.fullmove_number}. {move_text} ")
        else:  # Black move
            self.history_text.insert(tk.END, f"{move_text}\n")
        
        self.history_text.see(tk.END)
        
        # Update piece tracker if it's a computer move
        if not self.board.turn:  # Black (computer) move
            self.update_piece_tracker(move)
        
        # Make the move
        self.board.push(move)
        
        self.update_board()
        
        # If it's now computer's turn, schedule computer move
        if not self.board.turn and not self.board.is_game_over():
            self.root.after(500, self.computer_move)
    
    def print_move(self, move):   
        """Print computer move with piece names"""
        # Get the piece being moved
        piece = self.board.piece_at(move.from_square)
        piece_name = self.get_piece_name(move.from_square, piece)
        
        # Check if this is a capture before making the move
        is_capture = self.board.is_capture(move)
        captured_value = "false"
        
        if is_capture:
            captured_piece = self.board.piece_at(move.to_square)       
            captured_value = "true"
        
        # Publish move to ROS2 (only place where ROS2 is used)
        if self.ros_node:
            self.ros_node.publish_move(move, captured_value, piece_name)
        
        # Print move information with piece name
        from_square = chess.square_name(move.from_square)
        to_square = chess.square_name(move.to_square)
        
        if piece_name:
            print(f"Computer Move: {piece_name} from {str(move)}")
        else:
            print(f"Computer Move: {str(move)}")
            
        if is_capture:
            print(f"Captured: true")
        else:
            print(f"Captured: false")

    def computer_move(self):
        """Make computer move in a separate thread"""
        if self.game_over:
            return
        
        def get_computer_move():
            try:
                # Hard mode: 5 second thinking time
                result = self.engine.play(self.board, chess.engine.Limit(time=5.0))
                
                # Update UI in main thread
                self.root.after(0, lambda: self.finish_computer_move(result.move))
            except Exception as e:
                self.root.after(0, lambda: self.finish_computer_move(None))
        
        threading.Thread(target=get_computer_move, daemon=True).start()
    
    def finish_computer_move(self, move):
        """Finish the computer move in the main thread"""
        if move:
            self.print_move(move)
            self.make_move(move)
        else:
            self.status_label.config(text="Computer error!")
    
    def close(self):
        """Clean up resources"""
        if hasattr(self, 'engine') and self.engine:
            self.engine.quit()

def main():
    # Initialize ROS2
    try:
        rclpy.init()
        ros_node = ChessROS2Node()
        ros_enabled = True
        print("ROS2 initialized successfully")
    except Exception as e:
        print(f"Failed to initialize ROS2: {e}")
        print("Running without ROS2 support")
        ros_node = None
        ros_enabled = False
    
    root = tk.Tk()
    
    try:
        game = ChessGUI(root, ros_node)
        
        # ROS2 spinning in separate thread
        if ros_enabled:
            def spin_ros():
                try:
                    rclpy.spin(ros_node)
                except Exception as e:
                    print(f"ROS2 spinning error: {e}")
            
            ros_thread = threading.Thread(target=spin_ros, daemon=True)
            ros_thread.start()
        
        # Handle window closing
        def on_closing():
            game.close()
            if ros_enabled:
                ros_node.destroy_node()
                rclpy.shutdown()
            root.destroy()
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()
        
    except Exception as e:
        messagebox.showerror("Error", f"Failed to start chess game: {e}")
        print("\nLinux Installation Instructions:")
        print("1. Install Stockfish: sudo apt install stockfish")
        print("2. Install Python packages: pip install python-chess stockfish")
        print("3. Install ROS2: Follow ROS2 installation guide for your system")
        print("4. Install ROS2 Python packages: pip install rclpy")

if __name__ == "__main__":
    main()