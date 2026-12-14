#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import rospy
from beginner_tutorials.srv import AddTwoInts

def call(x, y):
    rospy.wait_for_service('/add_two_ints')
    try:
        proxy = rospy.ServiceProxy('/add_two_ints', AddTwoInts)
        return proxy(x, y).sum
    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: %s" % e)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: add_two_ints_client.py X Y")
        sys.exit(1)
    x, y = int(sys.argv[1]), int(sys.argv[2])
    print("Requesting %d + %d" % (x, y))
    print("Result: %d" % call(x, y))
