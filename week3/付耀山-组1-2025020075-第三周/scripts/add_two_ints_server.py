#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from beginner_tutorials.srv import AddTwoInts, AddTwoIntsResponse
import rospy

def handle_add(req):
    rospy.loginfo("Request: a=%d, b=%d" % (req.a, req.b))
    return AddTwoIntsResponse(req.a + req.b)

def server():
    rospy.init_node('add_two_ints_server')
    rospy.Service('/add_two_ints', AddTwoInts, handle_add)
    rospy.loginfo("Ready to add two ints.")
    rospy.spin()

if __name__ == '__main__':
    server()
