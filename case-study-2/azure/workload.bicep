targetScope = 'subscription'
param location string
@minLength(3)
@maxLength(40)
param appName string
@minLength(3)
@maxLength(40)
param mysqlName string
@secure()
@minLength(16)
param mysqlAdminPassword string
@secure()
@minLength(16)
param writerPassword string
@secure()
@minLength(32)
param apiKey string

resource net 'Microsoft.Resources/resourceGroups@2024-03-01' existing = { name: 'rg-kh-network' }
resource app 'Microsoft.Resources/resourceGroups@2024-03-01' existing = { name: 'rg-kh-app' }
resource data 'Microsoft.Resources/resourceGroups@2024-03-01' existing = { name: 'rg-kh-data' }
var tags = {
  Project: 'KnowledgeHub'
  Environment: 'Lab'
  Owner: 'InfraStudent'
  CaseStudy: 'CS2'
}

module database 'modules/mysql.bicep' = {
  name: 'kh-database'
  scope: data
  params: {
    location: location
    tags: tags
    mysqlName: mysqlName
    mysqlAdminPassword: mysqlAdminPassword
  }
}
module api 'modules/webapp.bicep' = {
  name: 'kh-app'
  scope: app
  params: {
    location: location
    tags: tags
    appName: appName
    integrationId: resourceId(net.name, 'Microsoft.Network/virtualNetworks/subnets', 'vnet-kh-spoke', 'snet-app-integration')
    mysqlHost: database.outputs.mysqlHost
    apiKey: apiKey
    writerPassword: writerPassword
  }
}
module dbEndpoint 'modules/endpoint.bicep' = {
  name: 'kh-db-endpoint'
  scope: net
  params: {
    location: location
    tags: tags
    endpointName: 'pe-kh-mysql'
    serviceId: database.outputs.dbId
    group: 'mysqlServer'
    zoneName: 'privatelink.mysql.database.azure.com'
  }
}
module webEndpoint 'modules/endpoint.bicep' = {
  name: 'kh-api-endpoint'
  scope: net
  dependsOn: [dbEndpoint]
  params: {
    location: location
    tags: tags
    endpointName: 'pe-kh-api'
    serviceId: api.outputs.webId
    group: 'sites'
    zoneName: 'privatelink.azurewebsites.net'
  }
}
output appId string = api.outputs.webId
output dbId string = database.outputs.dbId
output apiUrl string = 'https://${api.outputs.webHost}/api/v1/metrics'
output mysqlHost string = database.outputs.mysqlHost
