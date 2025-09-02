#!/usr/bin/env python3
import rclpy
import numpy as np
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
from my_robot_interfaces.msg import ChessCoordinates
from my_robot_interfaces.action import MoveTo # Your action definition
from rclpy.action import ActionServer
import time
from rclpy.executors import MultiThreadedExecutor

class MovePlotterNode(Node):
    def __init__(self):
        super().__init__('move_plotter_node2')
        
        # Action server
        self._action_server = ActionServer(
            self,
            MoveTo,
            'moveTo',
            self.execute_callback
        )
        
        # Publisher for sending trajectory goals
        self.publisher = self.create_publisher(JointTrajectory, '/arm_controller/joint_trajectory', 10)
        
        # Subscriber for joint states
        self.subscription = self.create_subscription(JointState, '/joint_states', self.joint_state_cb, 10)
        
        # Keep latest joint positions
        self.current_positions = {}
        
        # Track active goal
        self.target = None
        self.tolerance = 1e-3

    def execute_callback(self, goal_handle):
        self.get_logger().info(f"Received goal: x={goal_handle.request.x}, y={goal_handle.request.y}")
        self.target = (goal_handle.request.x, goal_handle.request.y)
        self.get_logger().info(f"target is goal: x={goal_handle.request.x}, y={goal_handle.request.y}")
        
        self.publish_trajectory(self.target)
        val = self.check_progress()
        print(val)
        
        goal_handle.succeed()
        result = MoveTo.Result()
        result.success = True
        return result

    def joint_state_cb(self, msg: JointState):
        """Store latest joint positions"""
        for name, pos in zip(msg.name, msg.position):
            if name in ['pen_slide', 'y_slide']:
                self.current_positions[name] = pos

    def publish_trajectory(self, target):
        """Send trajectory once"""
        x, y = target
        traj = JointTrajectory()
        traj.joint_names = ['pen_slide', 'y_slide']
        
        point = JointTrajectoryPoint()
        point.positions = [x, y]
        point.time_from_start.sec = 1 # reach in 1s
        traj.points.append(point)
        
        self.publisher.publish(traj)
        self.get_logger().info(f"📤 Published trajectory → X={x}, Y={y}")

    def check_progress(self):
        """Check if robot reached target"""
        if not self.target:
            return False # nothing to do
        
        while True:  # Loop instead of recursion
            if 'pen_slide' in self.current_positions and 'y_slide' in self.current_positions:
                current = [self.current_positions['pen_slide'], self.current_positions['y_slide']]
                
                if np.allclose(current, [self.target[0], self.target[1]], atol=self.tolerance):
                    self.get_logger().info(f"Reached target within tolerance → {current}")
                    self.target = None
                    return True
            
            time.sleep(1)  # Wait before checking again

def main(args=None):
    rclpy.init(args=args)
    node = MovePlotterNode()
    
    # Use MultiThreadedExecutor to allow concurrent message processing
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()