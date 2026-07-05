# -*- coding: utf-8 -*-
def classFactory(iface):
    from .nearest_point_finder import NearestPointFinder
    return NearestPointFinder(iface)
