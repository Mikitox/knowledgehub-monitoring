param location string
param tags object
param mysqlName string
@secure()
param mysqlAdminPassword string
resource server 'Microsoft.DBforMySQL/flexibleServers@2024-12-30' = {
  name: mysqlName
  location: location
  tags: tags
  sku: { name: 'Standard_B1ms', tier: 'Burstable' }
  properties: {
    createMode: 'Default'
    version: '8.4'
    administratorLogin: 'kh_admin'
    administratorLoginPassword: mysqlAdminPassword
    storage: { storageSizeGB: 32, autoGrow: 'Disabled' }
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
    network: { publicNetworkAccess: 'Disabled' }
  }
}
resource db 'Microsoft.DBforMySQL/flexibleServers/databases@2023-12-30' = {
  parent: server
  name: 'knowledgehub'
  properties: { charset: 'utf8mb4', collation: 'utf8mb4_unicode_ci' }
}
resource logs 'Microsoft.DBforMySQL/flexibleServers/configurations@2023-12-30' = {
  parent: server
  name: 'slow_query_log'
  dependsOn: [db]
  properties: { source: 'user-override', value: 'ON' }
}
output dbId string = server.id
output mysqlHost string = server.properties.fullyQualifiedDomainName
