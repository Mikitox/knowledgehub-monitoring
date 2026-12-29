param location string
param tags object
param gatewaySubnetId string
@minLength(7)
param peerPublicIp string
@secure()
@minLength(24)
param vpnKey string

resource pip 'Microsoft.Network/publicIPAddresses@2024-05-01' = {
  name: 'pip-kh-vpn'
  location: location
  tags: tags
  sku: { name: 'Standard' }
  properties: { publicIPAllocationMethod: 'Static' }
}
resource gateway 'Microsoft.Network/virtualNetworkGateways@2024-05-01' = {
  name: 'vgw-kh'
  location: location
  tags: tags
  properties: {
    gatewayType: 'Vpn'
    vpnType: 'RouteBased'
    vpnGatewayGeneration: 'Generation1'
    sku: { name: 'VpnGw1AZ', tier: 'VpnGw1AZ' }
    activeActive: false
    enableBgp: false
    ipConfigurations: [
      {
        name: 'gateway-ip'
        properties: {
          privateIPAllocationMethod: 'Dynamic'
          subnet: { id: gatewaySubnetId }
          publicIPAddress: { id: pip.id }
        }
      }
    ]
  }
}
resource local 'Microsoft.Network/localNetworkGateways@2024-05-01' = {
  name: 'lng-kh-school'
  location: location
  tags: tags
  properties: {
    gatewayIpAddress: peerPublicIp
    localNetworkAddressSpace: { addressPrefixes: ['192.168.10.0/24'] }
  }
}
resource connection 'Microsoft.Network/connections@2024-05-01' = {
  name: 'vpn-kh-school'
  location: location
  tags: tags
  properties: {
    connectionType: 'IPsec'
    connectionProtocol: 'IKEv2'
    enableBgp: false
    virtualNetworkGateway1: { id: gateway.id, properties: {} }
    localNetworkGateway2: { id: local.id, properties: {} }
    sharedKey: vpnKey
    ipsecPolicies: [
      {
        ikeEncryption: 'AES256'
        ikeIntegrity: 'SHA256'
        dhGroup: 'DHGroup14'
        ipsecEncryption: 'AES256'
        ipsecIntegrity: 'SHA256'
        pfsGroup: 'PFS2048'
        saLifeTimeSeconds: 27000
        saDataSizeKilobytes: 102400000
      }
    ]
  }
}
