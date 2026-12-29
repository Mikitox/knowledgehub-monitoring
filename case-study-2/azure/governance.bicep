targetScope = 'subscription'
@description('Approved region. Global DNS and metric resources are excluded.')
param location string
@description('Leave false while reviewing the compliance report')
param enforce bool = false
@description('Existing Entra security group object IDs. Empty inputs skip each assignment.')
param networkGroup string = ''
param webGroup string = ''
param reviewerGroup string = ''
@description('Optional school-approved, MySQL-specific deployer role definition resource ID')
param mysqlRoleId string = ''
param dataGroup string = ''
var groupNames = ['rg-kh-network', 'rg-kh-app', 'rg-kh-data']

resource tagRule 'Microsoft.Authorization/policyDefinitions@2023-04-01' = {
  name: 'kh-cs2-required-tags'
  properties: {
    displayName: 'Knowledge Hub | Project and Environment tags'
    policyType: 'Custom'
    mode: 'Indexed'
    policyRule: {
      if: {
        anyOf: [
          { field: 'tags[Project]', notEquals: 'KnowledgeHub' }
          { field: 'tags[Environment]', notEquals: 'Lab' }
        ]
      }
      then: { effect: 'deny' }
    }
  }
}
resource regionRule 'Microsoft.Authorization/policyDefinitions@2023-04-01' = {
  name: 'kh-cs2-allowed-location'
  properties: {
    displayName: 'Knowledge Hub | Lab region'
    policyType: 'Custom'
    mode: 'Indexed'
    policyRule: {
      if: {
        allOf: [
          { field: 'location', notEquals: 'global' }
          { field: 'location', notEquals: location }
        ]
      }
      then: { effect: 'deny' }
    }
  }
}
resource initiative 'Microsoft.Authorization/policySetDefinitions@2023-04-01' = {
  name: 'kh-cs2-guardrails'
  properties: {
    displayName: 'Knowledge Hub | Tags and location'
    policyType: 'Custom'
    policyDefinitions: [
      { policyDefinitionId: tagRule.id, policyDefinitionReferenceId: 'tags' }
      { policyDefinitionId: regionRule.id, policyDefinitionReferenceId: 'region' }
    ]
  }
}
var readerId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions','acdd72a7-3385-48ef-bd42-f606fba81ae7')
var roleLists = [
  [
    { group: networkGroup, role: subscriptionResourceId('Microsoft.Authorization/roleDefinitions','4d97b98b-1d4f-4787-a291-c67834d212e7') }
  ]
  [
    { group: webGroup, role: subscriptionResourceId('Microsoft.Authorization/roleDefinitions','de139f84-1756-47ae-9be6-808fbbe84772') }
    { group: webGroup, role: subscriptionResourceId('Microsoft.Authorization/roleDefinitions','2cc479cb-7b4d-49a8-b449-8c00fd0f0a4b') }
  ]
  [
    { group: dataGroup, role: mysqlRoleId }
  ]
]
module apply 'modules/scoped-access.bicep' = [for (name, i) in groupNames: {
  name: 'scope-${name}'
  scope: resourceGroup(name)
  params: {
    enforce: enforce
    policyId: initiative.id
    roles: concat(roleLists[i], [{ group: reviewerGroup, role: readerId }])
  }
}]
