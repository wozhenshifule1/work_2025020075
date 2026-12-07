#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy

rospy.init_node('hello_ros', anonymous=True)
rospy.loginfo("Hello ROS!")
