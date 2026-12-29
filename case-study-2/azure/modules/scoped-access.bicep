param policyId string
param enforce bool
param roles array

resource assign 'Microsoft.Authorization/policyAssignments@2024-04-01' = {
  name: 'kh-cs2'
  properties: {
    displayName: 'Knowledge Hub | Project resources'
    policyDefinitionId: policyId
    enforcementMode: enforce ? 'Default' : 'DoNotEnforce'
  }
}
resource access 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for r in roles: if (!empty(r.group) && !empty(r.role)) {
  name: guid(resourceGroup().id, r.group, r.role)
  properties: {
    principalType: 'Group'
    principalId: r.group
    roleDefinitionId: r.role
  }
}]
