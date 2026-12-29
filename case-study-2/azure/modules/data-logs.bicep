param mysqlName string
param workspaceId string
param actionGroupId string
param cpuThreshold int
param tags object
resource db 'Microsoft.DBforMySQL/flexibleServers@2024-12-30' existing = { name: mysqlName }
resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'kh-mysql-to-workspace'
  scope: db
  properties: {
    workspaceId: workspaceId
    logs: [{ category: 'MySqlSlowLogs', enabled: true }]
    metrics: [{ category: 'AllMetrics', enabled: true }]
  }
}
resource alert 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: 'kh-mysql-cpu-high'
  location: 'global'
  tags: tags
  properties: {
    description: 'Knowledge Hub MySQL average CPU is over ${cpuThreshold}% for five minutes.'
    severity: 2
    enabled: true
    scopes: [db.id]
    evaluationFrequency: 'PT1M'
    windowSize: 'PT5M'
    autoMitigate: true
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'CPU'
          metricName: 'cpu_percent'
          metricNamespace: 'Microsoft.DBforMySQL/flexibleServers'
          criterionType: 'StaticThresholdCriterion'
          operator: 'GreaterThan'
          timeAggregation: 'Average'
          threshold: cpuThreshold
        }
      ]
    }
    actions: [{ actionGroupId: actionGroupId }]
  }
}
