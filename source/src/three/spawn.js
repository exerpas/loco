import Builder from './builder.worker.js?worker&inline'

export const spawnBuilder = () => new Builder()
