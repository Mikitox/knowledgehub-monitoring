using '../foundation.bicep'
param location = readEnvironmentVariable('KH_LOCATION')
param enableVpn = false
param enableResolver = false
param peerPublicIp = readEnvironmentVariable('KH_VPN_PEER', '')
param vpnKey = readEnvironmentVariable('KH_VPN_KEY', '')
param allowDbSetup = false
