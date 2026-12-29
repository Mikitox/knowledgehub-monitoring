using '../monitoring.bicep'
param location = readEnvironmentVariable('KH_LOCATION')
param appName = readEnvironmentVariable('KH_WEB_NAME')
param mysqlName = readEnvironmentVariable('KH_DB_NAME')
param actionGroupId = readEnvironmentVariable('KH_ACTION_GROUP_ID')
param cpuThreshold = 80
