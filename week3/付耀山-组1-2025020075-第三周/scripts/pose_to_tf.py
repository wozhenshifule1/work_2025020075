#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy
import tf.transformations as tft
from tf2_ros import TransformBroadcaster
from geometry_msgs.msg import TransformStamped
from turtlesim.msg import Pose

first = None
br = None

def cb(msg):
    global first
    if first is None:
        first = (msg.x, msg.y)
    t = TransformStamped()
    t.header.stamp = rospy.Time.now()
    t.header.frame_id = 'odom'
    t.child_frame_id = 'base_link'
    t.transform.translation.x = msg.x - first[0]
    t.transform.translation.y = msg.y - first[1]
    t.transform.translation.z = 0.0
    q = tft.quaternion_from_euler(0, 0, msg.theta)
    t.transform.rotation.x = q[0]
    t.transform.rotation.y = q[1]
    t.transform.rotation.z = q[2]
    t.transform.rotation.w = q[3]
    br.sendTransform(t)

if __name__ == '__main__':
    rospy.init_node('pose_to_tf')
    br = TransformBroadcaster()
    rospy.Subscriber('/turtle1/pose', Pose, cb)
    rospy.spin()
