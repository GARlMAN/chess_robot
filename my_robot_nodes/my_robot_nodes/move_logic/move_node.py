#!/usr/bin/env python3

import rclpy
import numpy as np
from rclpy.node import Node
from moveit.planning import MoveItPy
from moveit.core.robot_state import RobotState
from sensor_msgs.msg import JointState
from my_robot_interfaces.msg import ChessCoordinates

import time

class MovePlotterNode(Node):
    def __init__(self):
        super().__init__('move_plotter_node')
        
        # Initialize MoveItPy
        self.moveit_py = MoveItPy(node_name='move_plotter_node')
        self.arm_planner = self.moveit_py.get_planning_component("arm")
        self.robot_model = self.moveit_py.get_robot_model()
        
        self.get_logger().info("MovePlotterNode initialized")
            # Subscriber for current state
        self.subscription = self.create_subscription(JointState, '/joint_states', self.joint_state_cb, 10)
        self.current_positions = {}
        self.move_sub = self.create_subscription(ChessCoordinates, '/move/arm', self.move_command_cb, 10)


    def joint_state_cb(self, msg: JointState):
        """Store latest joint positions"""
        for name, pos in zip(msg.name, msg.position):
            if name in ['pen_slide', 'y_slide']:  # only keep what we care about
                self.current_positions[name] = pos

    def move_command_cb(self, msg: ChessCoordinates):
        """Callback when receiving chess coordinates"""
        self.get_logger().info(f"Received target: x={msg.end_x}, y={msg.end_y}")
        self.move_to(msg.end_x, msg.end_y)

    def move_to(self, x: float, y: float,  tolerance: float = 1e-2):
        """Move joints to x,y positions smoothly"""

        # Create goal state
        arm_goal_state = RobotState(self.robot_model)
        arm_goal_state.set_joint_group_positions("arm", np.array([x, y]))
        
        # Plan and execute
        self.arm_planner.set_start_state_to_current_state()
        self.arm_planner.set_goal_state(robot_state=arm_goal_state)
        
        plan_result = self.arm_planner.plan()
        self.moveit_py.execute(plan_result.trajectory, controllers=[])

        while rclpy.ok():
            rclpy.spin_once(self, timeout_sec=0.1)

            if 'pen_slide' in self.current_positions and 'y_slide' in self.current_positions:
                current = [self.current_positions['pen_slide'], self.current_positions['y_slide']]

                if np.allclose(current, [x, y], atol=tolerance):
                    self.get_logger().info(f"Reached target within tolerance → {current}")
                    time.sleep(1)
                    return True



def main(args=None):
    rclpy.init(args=args)
    node = MovePlotterNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()