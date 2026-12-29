param location string
param tags object
param endpointName string
param serviceId string
param group string
param zoneName string
resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-05-01' existing = {
  name: 'vnet-kh-spoke/snet-private-endpoints'
}
resource zone 'Microsoft.Network/privateDnsZones@2024-06-01' existing = { name: zoneName }
resource pe 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: endpointName
  location: location
  tags: tags
  properties: {
    subnet: { id: subnet.id }
    privateLinkServiceConnections: [
      {
        name: '${endpointName}-connection'
        properties: {
          privateLinkServiceId: serviceId
          groupIds: [group]
        }
      }
    ]
  }
}
resource groupLink 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: pe
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'private-zone'
        properties: { privateDnsZoneId: zone.id }
      }
    ]
  }
}
