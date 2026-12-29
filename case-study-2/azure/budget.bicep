targetScope = 'subscription'
@description('Authorized monthly amount in the subscription billing currency')
@minValue(1)
param monthlyLimit int
@description('First day of the current billing month, for example YYYY-MM-01T00:00:00Z')
param startDate string
@minLength(1)
param recipients array

var delivery = {
  enabled: true
  operator: 'GreaterThanOrEqualTo'
  thresholdType: 'Actual'
  contactEmails: recipients
}
resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: 'knowledgehub-cs2-monthly'
  properties: {
    category: 'Cost'
    amount: monthlyLimit
    timeGrain: 'Monthly'
    timePeriod: { startDate: startDate }
    filter: {
      dimensions: {
        name: 'ResourceGroupName'
        operator: 'In'
        values: ['rg-kh-network', 'rg-kh-app', 'rg-kh-data']
      }
    }
    notifications: {
      Half: union(delivery, { threshold: 50 })
      Warning: union(delivery, { threshold: 80 })
      Full: union(delivery, { threshold: 100 })
    }
  }
}
