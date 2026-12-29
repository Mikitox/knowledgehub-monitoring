targetScope = 'subscription'

@description('Region approved for this course subscription')
param location string
param enableResolver bool = false
param enableVpn bool = false
param allowDbSetup bool = false
param peerPublicIp string = ''
@secure()
param vpnKey string = ''

var tags = {
  Project: 'KnowledgeHub'
  Environment: 'Lab'
  Owner: 'InfraStudent'
  CaseStudy: 'CS2'
}

resource groups 'Microsoft.Resources/resourceGroups@2024-03-01' = [for name in ['rg-kh-network', 'rg-kh-app', 'rg-kh-data']: {
  name: name
  location: location
  tags: tags
}]
module network 'modules/network.bicep' = {
  name: 'kh-network'
  scope: groups[0]
  params: {
    location: location
    tags: tags
    enableResolver: enableResolver
    enableVpn: enableVpn
    allowDbSetup: allowDbSetup
    peerPublicIp: peerPublicIp
    vpnKey: vpnKey
  }
}
output hubId string = network.outputs.hubId
output spokeId string = network.outputs.spokeId
