try:
    import pymysql
    pymysql.install_as_MySQLdb()
except ImportError:
    # PyMySQL not installed; DB connection will fail until a MySQL driver is installed.
    pass

# empty on purpose
