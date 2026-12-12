"""
Configure PyMySQL as the MySQLdb adapter for Django on Windows / Python 3.13.
"""
import pymysql

pymysql.version_info = (2, 2, 7, "final", 0)
pymysql.install_as_MySQLdb()
