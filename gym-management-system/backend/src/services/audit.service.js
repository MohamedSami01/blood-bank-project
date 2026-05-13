const Audit = require('../models/audit.model');

async function createLog({ actor, action, resourceType, resourceId, data }){
  const a = new Audit({ actor, action, resourceType, resourceId, data });
  return a.save();
}

module.exports = { createLog };
