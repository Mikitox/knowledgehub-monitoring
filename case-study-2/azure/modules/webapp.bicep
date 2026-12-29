param location string
param tags object
param appName string
param mysqlHost string
param integrationId string
@secure()
param writerPassword string
@secure()
param apiKey string

resource plan 'Microsoft.Web/serverfarms@2024-04-01' = {
  name: 'plan-kh-linux'
  location: location
  tags: tags
  kind: 'linux'
  sku: { name: 'B1', tier: 'Basic', capacity: 1 }
  properties: { reserved: true }
}
resource site 'Microsoft.Web/sites@2024-04-01' = {
  name: appName
  location: location
  tags: tags
  kind: 'app,linux'
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    publicNetworkAccess: 'Disabled'
    virtualNetworkSubnetId: integrationId
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.12'
      appCommandLine: 'gunicorn --bind 0.0.0.0:8000 --workers 2 --timeout 90 wsgi:app'
      alwaysOn: true
      minTlsVersion: '1.2'
      scmMinTlsVersion: '1.2'
      ftpsState: 'Disabled'
      appSettings: [
        { name: 'KH_DB_BACKEND', value: 'mysql' }
        { name: 'KH_API_KEY', value: apiKey }
        { name: 'KH_MYSQL_HOST', value: mysqlHost }
        { name: 'KH_MYSQL_PORT', value: '3306' }
        { name: 'KH_MYSQL_DATABASE', value: 'knowledgehub' }
        { name: 'KH_MYSQL_USER', value: 'kh_writer' }
        { name: 'KH_MYSQL_PASSWORD', value: writerPassword }
        { name: 'KH_MYSQL_SSL_CA', value: '/etc/ssl/certs/ca-certificates.crt' }
        { name: 'SCM_DO_BUILD_DURING_DEPLOYMENT', value: 'true' }
      ]
    }
  }
}
resource console 'Microsoft.Web/sites/config@2024-04-01' = {
  parent: site
  name: 'logs'
  properties: {
    applicationLogs: { fileSystem: { level: 'Information' } }
    httpLogs: { fileSystem: { enabled: true, retentionInDays: 3, retentionInMb: 35 } }
  }
}
output webId string = site.id
output webHost string = site.properties.defaultHostName
