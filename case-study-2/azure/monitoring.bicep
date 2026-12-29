targetScope = 'subscription'
param location string
param appName string
param mysqlName string
@description('Resource ID of an existing approved notification action group')
@minLength(50)
param actionGroupId string
@minValue(1)
@maxValue(100)
param cpuThreshold int = 80

resource app 'Microsoft.Resources/resourceGroups@2024-03-01' existing = { name: 'rg-kh-app' }
resource data 'Microsoft.Resources/resourceGroups@2024-03-01' existing = { name: 'rg-kh-data' }
var tags = {
  Project: 'KnowledgeHub'
  Environment: 'Lab'
  Owner: 'InfraStudent'
  CaseStudy: 'CS2'
}

module appLogs 'modules/app-logs.bicep' = {
  scope: app
  name: 'kh-app-logs'
  params: {
    location: location
    appName: appName
    tags: tags
  }
}
module dbLogs 'modules/data-logs.bicep' = {
  scope: data
  name: 'kh-data-logs'
  params: {
    mysqlName: mysqlName
    workspaceId: appLogs.outputs.workspaceId
    actionGroupId: actionGroupId
    cpuThreshold: cpuThreshold
    tags: tags
  }
}
