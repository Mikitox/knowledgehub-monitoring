param location string
param appName string
param tags object
resource app 'Microsoft.Web/sites@2024-04-01' existing = { name: appName }
resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'law-kh-${uniqueString(resourceGroup().id)}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}
resource logs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'kh-app-to-workspace'
  scope: app
  properties: {
    workspaceId: workspace.id
    logs: [
      { category: 'AppServiceConsoleLogs', enabled: true }
      { category: 'AppServiceHTTPLogs', enabled: true }
    ]
    metrics: [{ category: 'AllMetrics', enabled: true }]
  }
}
output workspaceId string = workspace.id
