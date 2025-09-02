from setuptools import find_packages, setup
import os
from glob import glob


package_name = 'my_robot_nodes'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*')))
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gari',
    maintainer_email='garimanjohal@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'move_node = my_robot_nodes.move_logic.move_node:main', 
             'move_node2 = my_robot_nodes.move_logic.move_node2:main',
             'chess_translator_node = my_robot_nodes.move_logic.chess_translator_node:main',
             'chess_node = my_robot_nodes.chess_logic.chess_node:main',

                                         ],
    },
)
