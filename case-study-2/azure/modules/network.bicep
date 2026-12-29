param location string
param tags object
param enableResolver bool
param enableVpn bool
param allowDbSetup bool
param peerPublicIp string
@secure()
param vpnKey string

// Explicit allow rules come before the deny. NSGs are stateful.
func rule(name string, priority int, action string, direction string, protocol string, source string, destination string, destPort string) object => {
  name: name
  properties: {
    priority: priority
    access: action
    direction: direction
    protocol: protocol
    sourceAddressPrefix: source
    sourcePortRange: '*'
    destinationAddressPrefix: destination
    destinationPortRange: destPort
  }
}

var dns = '10.60.0.32/28'
var endpoints = '10.61.1.0/27'
var integration = '10.61.2.0/26'
var validation = '10.61.3.0/27'
var endDeny = rule('DenyOtherInbound', 4000, 'Deny', 'Inbound', '*', '*', '*', '*')
var groupConfig = [
  {
    name: 'nsg-kh-resolver'
    rules: [
      rule('AdDnsTcp', 100, 'Allow', 'Inbound', 'Tcp', '192.168.10.10/32', dns, '53')
      rule('AdDnsUdp', 110, 'Allow', 'Inbound', 'Udp', '192.168.10.10/32', dns, '53')
      endDeny
    ]
  }
  {
    name: 'nsg-kh-pe'
    rules: concat([
      rule('UbuntuHttps', 100, 'Allow', 'Inbound', 'Tcp', '192.168.10.30/32', endpoints, '443')
      rule('ApiToMySQL', 110, 'Allow', 'Inbound', 'Tcp', integration, endpoints, '3306')
      rule('PrivateDeploymentHttps', 120, 'Allow', 'Inbound', 'Tcp', validation, endpoints, '443')
      endDeny
    ], allowDbSetup ? [rule('TemporarySchemaSetup', 130, 'Allow', 'Inbound', 'Tcp', validation, endpoints, '3306')] : [])
  }
  {
    name: 'nsg-kh-integration'
    rules: [
      endDeny
      rule('AppToMySQL', 100, 'Allow', 'Outbound', 'Tcp', integration, endpoints, '3306')
      rule('BlockOtherPrivate', 200, 'Deny', 'Outbound', '*', '*', 'VirtualNetwork', '*')
    ]
  }
  {
    name: 'nsg-kh-validation'
    rules: concat([
      endDeny
      rule('DeployHttps', 100, 'Allow', 'Outbound', 'Tcp', validation, endpoints, '443')
      rule('BlockOtherPrivate', 200, 'Deny', 'Outbound', '*', '*', 'VirtualNetwork', '*')
    ], allowDbSetup ? [rule('TemporarySchemaSetup', 110, 'Allow', 'Outbound', 'Tcp', validation, endpoints, '3306')] : [])
  }
]
resource nsgs 'Microsoft.Network/networkSecurityGroups@2024-05-01' = [for c in groupConfig: {
  name: c.name
  location: location
  tags: tags
  properties: { securityRules: c.rules }
}]

resource hub 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'vnet-kh-hub'
  location: location
  tags: tags
  properties: {
    addressSpace: { addressPrefixes: ['10.60.0.0/16'] }
    subnets: [
      {
        name: 'GatewaySubnet'
        properties: { addressPrefix: '10.60.0.0/27' }
      }
      {
        name: 'snet-dns-in'
        properties: {
          addressPrefix: dns
          networkSecurityGroup: { id: nsgs[0].id }
          delegations: [
            {
              name: 'resolver'
              properties: { serviceName: 'Microsoft.Network/dnsResolvers' }
            }
          ]
        }
      }
    ]
  }
}

resource spoke 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'vnet-kh-spoke'
  location: location
  tags: tags
  properties: {
    addressSpace: { addressPrefixes: ['10.61.0.0/16'] }
    subnets: [
      {
        name: 'snet-private-endpoints'
        properties: {
          addressPrefix: endpoints
          networkSecurityGroup: { id: nsgs[1].id }
          privateEndpointNetworkPolicies: 'NetworkSecurityGroupEnabled'
        }
      }
      {
        name: 'snet-app-integration'
        properties: {
          addressPrefix: integration
          networkSecurityGroup: { id: nsgs[2].id }
          delegations: [
            {
              name: 'webapp'
              properties: { serviceName: 'Microsoft.Web/serverFarms' }
            }
          ]
        }
      }
      {
        name: 'snet-validation'
        properties: {
          addressPrefix: validation
          defaultOutboundAccess: false
          networkSecurityGroup: { id: nsgs[3].id }
        }
      }
    ]
  }
}

module vpn 'vpn.bicep' = if (enableVpn) {
  name: 'kh-vpn'
  params: {
    location: location
    tags: tags
    gatewaySubnetId: '${hub.id}/subnets/GatewaySubnet'
    peerPublicIp: peerPublicIp
    vpnKey: vpnKey
  }
}
resource toSpoke 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2024-05-01' = {
  parent: hub
  name: 'hub-to-spoke'
  dependsOn: [vpn]
  properties: {
    remoteVirtualNetwork: { id: spoke.id }
    allowVirtualNetworkAccess: true
    allowForwardedTraffic: true
    allowGatewayTransit: enableVpn
    useRemoteGateways: false
  }
}
resource toHub 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2024-05-01' = {
  parent: spoke
  name: 'spoke-to-hub'
  dependsOn: [toSpoke]
  properties: {
    remoteVirtualNetwork: { id: hub.id }
    allowVirtualNetworkAccess: true
    allowForwardedTraffic: true
    allowGatewayTransit: false
    useRemoteGateways: enableVpn
  }
}

resource resolver 'Microsoft.Network/dnsResolvers@2022-07-01' = if (enableResolver) {
  name: 'dns-kh-hub'
  location: location
  tags: tags
  properties: { virtualNetwork: { id: hub.id } }
}
resource inbound 'Microsoft.Network/dnsResolvers/inboundEndpoints@2022-07-01' = if (enableResolver) {
  parent: resolver
  name: 'inbound'
  location: location
  tags: tags
  properties: {
    ipConfigurations: [
      {
        privateIpAllocationMethod: 'Static'
        privateIpAddress: '10.60.0.36'
        subnet: { id: '${hub.id}/subnets/snet-dns-in' }
      }
    ]
  }
}

module zones 'zone.bicep' = [for zoneName in ['privatelink.azurewebsites.net','privatelink.mysql.database.azure.com']: {
  name: 'zone-${uniqueString(zoneName)}'
  params: {
    zoneName: zoneName
    hubId: hub.id
    spokeId: spoke.id
    tags: tags
  }
}]
output hubId string = hub.id
output spokeId string = spoke.id
