#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from std_msgs.msg import String
import rospy

def callback(data):
    rospy.loginfo("I heard: [%s]" % data.data)

rospy.init_node('listener', anonymous=True)
rospy.Subscriber('chatter', String, callback)
rospy.spin()
