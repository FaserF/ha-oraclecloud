from logging import Logger, getLogger

DOMAIN = "oraclecloud"

LOGGER: Logger = getLogger(DOMAIN)

CONF_TENANCY = "tenancy"
CONF_USER = "user"
CONF_FINGERPRINT = "fingerprint"
CONF_REGION = "region"
CONF_KEY_CONTENT = "key_content"

CONF_COMPARTMENT = "compartment"
CONF_INSTANCE_ID = "instance_id"

# Update opt-out configuration keys (all default True)
CONF_ENABLE_OS_UPDATES = "enable_os_updates"
CONF_ENABLE_COMPUTE_IMAGE_UPDATES = "enable_compute_image_updates"
CONF_ENABLE_DATABASE_UPDATES = "enable_database_updates"
CONF_ENABLE_MYSQL_UPDATES = "enable_mysql_updates"
CONF_ENABLE_OKE_UPDATES = "enable_oke_updates"
CONF_AUTO_BACKUP = "auto_backup"
CONF_BACKUP_RETENTION_DAYS = "backup_retention_days"
SERVICE_CREATE_BACKUP = "create_backup"

ATTR_OCID = "ocid"
ATTR_REGION = "region"
ATTR_SHAPE = "shape"
ATTR_AVAILABILITY_DOMAIN = "availability_domain"
ATTR_PUBLIC_IP = "public_ip"
ATTR_OS = "os"
ATTR_OS_VERSION = "os_version"
