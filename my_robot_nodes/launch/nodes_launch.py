import os
from launch import LaunchDescription
from moveit_configs_utils import MoveItConfigsBuilder
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
from pathlib import Path

def generate_launch_description():
    # Launch argument for simulation time

    # Build MoveIt config from your package
    moveit_config = (
        MoveItConfigsBuilder("my_robot", package_name="my_robot_moveit")
        .robot_description(
            file_path=os.path.join(
                get_package_share_directory("my_robot_description"),
                "urdf",
                "my_robot.urdf.xacro"
            )
        )
        .robot_description_semantic(file_path="config/my_robot.srdf")
        .trajectory_execution(file_path="config/moveit_controllers.yaml")
        .planning_pipelines(pipelines=["ompl"])
        .moveit_cpp(file_path="config/moveit_cpp.yaml")
        .to_moveit_configs()
    )

    my_move_node = Node(
        package="my_robot_nodes",
        executable="move_node2",
        parameters=[moveit_config.to_dict(),
                    {"use_sim_time": True}],
        output="screen"
    )
    
    return LaunchDescription([
        my_move_node,
    ])