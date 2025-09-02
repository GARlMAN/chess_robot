#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.executors import MultiThreadedExecutor
from my_robot_interfaces.msg import ChessMove
from my_robot_interfaces.action import MoveTo
import asyncio
import threading
import time
from std_msgs.msg import Float64MultiArray, String


class ChessTranslatorNode(Node):
    def __init__(self):
        super().__init__('chess_translator_node')
        
        # Subscriber: chess moves (e.g. "e2e4")
        self.subscription = self.create_subscription(
            ChessMove,
            'chess_moves/stockfish',
            self.listener_callback,
            10
        )
        self.publisher_endfactor = self.create_publisher(
            Float64MultiArray,
            '/pen_endfactor_controller/commands',
            10
        )
        self.publisher_magnet = self.create_publisher(String, '/magnetic/command', 10)


        # Action client for move commands
        self._action_client = ActionClient(self, MoveTo, 'moveTo')
        
        self.get_logger().info("Chess Translator Node started, listening for moves...")
        
        # Board mapping
        self.mapping = {
            "a": 1, "b": 2, "c": 3, "d": 4,
            "e": 5, "f": 6, "g": 7, "h": 8
        }
        
        # Geometry (tune these for your board)
        self.first_x = 0.087
        self.first_y = 0.087
        self.side = 0.0321
        self.diagonal = 0.0453

    def listener_callback(self, msg):
        move = msg.move
        start_square = move[0:2]
        end_square = move[2:]
        
        self.get_logger().info(f"Received chess move: {start_square} -> {end_square}")
        # Schedule coroutine on background loop
        asyncio.run_coroutine_threadsafe(
            self.handle_moves(start_square, end_square, msg.name), self.loop
        )

    async def handle_moves(self, start_square, end_square, magnet_msg):
        # Convert both squares to coordinates
        start_x, start_y = self.square_to_coords(start_square)
        end_x, end_y = self.square_to_coords(end_square)

        self.get_logger().info(
            f"Start coords: ({start_x:.3f}, {start_y:.3f}), "
            f"End coords: ({end_x:.3f}, {end_y:.3f})"
        )

        # Wait for action server
        if not self._action_client.wait_for_server(timeout_sec=1.0):
            self.get_logger().error("Action server not available!")
            return



        # Create and send goal-----------------------------------------------------------------------------
        start = MoveTo.Goal()
        start.x = float(start_x)
        start.y = float(start_y)



        # First goal
        await self.move_node(start)

        #start_square
        msg = Float64MultiArray()
        msg.data = [0.1]
        self.publisher_endfactor.publish(msg)
        self.get_logger().info(f'Published: {msg.data}')
        await asyncio.sleep(15)

        #attaching to the magnet 
        magnet_msg_final = String()
        magnet_msg_final.data = "attach:" +  str(magnet_msg)
        self.publisher_magnet.publish(magnet_msg_final)

        #end goal
        end = MoveTo.Goal()
        end.x = float(end_x)
        end.y = float(end_y)
        await self.move_node(end)

        magnet_msg_final.data = "detach" 
        self.publisher_magnet.publish(magnet_msg_final)

        down = Float64MultiArray()
        down.data = [0.0]
        self.publisher_endfactor.publish(down)
        self.get_logger().info(f'Published down: {down.data}')
        await asyncio.sleep(11)



    def square_to_coords(self, square: str):
        """Convert chess square (e.g. 'e4') into real-world (x, y)."""
        file = square[0].lower()
        rank = int(square[1]) 
        
        col = abs(self.mapping[file] - 9)
        row = rank
        
        x = self.first_x + (col - 1) * self.side
        y = self.first_y + (row - 1) * self.side
        
        return x, y

    async def move_node(self, goal):
        self.get_logger().info(f"Sending move goal: x={goal.x:.3f}, y={goal.y:.3f}")

        goal_handle = await self._action_client.send_goal_async(goal)

        if not goal_handle.accepted:
            self.get_logger().error("❌ Goal was rejected by server")
            return
        
        result = await goal_handle.get_result_async()

        if result.result.success:
            self.get_logger().info("✅ Goal completed successfully!")
        else:
            self.get_logger().error("❌ Move failed!")


def main(args=None):
    rclpy.init(args=args)
    node = ChessTranslatorNode()

    # Create asyncio loop in background thread
    loop = asyncio.new_event_loop()
    node.loop = loop
    threading.Thread(target=loop.run_forever, daemon=True).start()

    # Spin ROS2 executor
    executor = MultiThreadedExecutor()
    try:
        executor.add_node(node)
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
        loop.call_soon_threadsafe(loop.stop)


if __name__ == '__main__':
    main()
