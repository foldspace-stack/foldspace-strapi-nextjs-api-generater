import { strapiSdk, CollectionTypeManager } from '@/utils/strapi'

export const entryClient: CollectionTypeManager =
  strapiSdk.collection('config-records')