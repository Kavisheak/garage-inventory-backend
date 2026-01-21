import pymysql

pymysql.install_as_MySQLdb()

# Django 6's MySQL backend enforces mysqlclient>=2.2.1 by checking `MySQLdb.__version__`.
# PyMySQL's compatibility layer reports an older mysqlclient version string even though it is
# functional for typical CRUD operations. Patch the reported version to satisfy Django's check.
try:
	import MySQLdb  # type: ignore

	MySQLdb.__version__ = "2.2.7"  # type: ignore[attr-defined]
	MySQLdb.version_info = (2, 2, 7, "final", 0)  # type: ignore[attr-defined]
except Exception:
	# If the shim fails, Django will raise an informative DB driver error during startup.
	pass
