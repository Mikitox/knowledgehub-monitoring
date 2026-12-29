using '../workload.bicep'
param location = readEnvironmentVariable('KH_LOCATION')
param appName = readEnvironmentVariable('KH_WEB_NAME')
param mysqlName = readEnvironmentVariable('KH_DB_NAME')
param mysqlAdminPassword = readEnvironmentVariable('KH_ADMIN_PASSWORD')
param writerPassword = readEnvironmentVariable('KH_MYSQL_PASSWORD')
param apiKey = readEnvironmentVariable('KH_API_KEY')
