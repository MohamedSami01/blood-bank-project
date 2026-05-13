// Simple local JSON backup helper (reads from Mongo and writes snapshot.json)
// This file is a placeholder. Implement backup logic with mongoose connection and models.

const fs = require('fs');
const path = require('path');

const BACKUP_PATH = process.env.BACKUP_PATH || path.join(__dirname, '..', 'backups');

function ensureBackupDir(){
  if(!fs.existsSync(BACKUP_PATH)) fs.mkdirSync(BACKUP_PATH, { recursive: true });
}

function createSnapshot(filename='snapshot.json', data={}){
  ensureBackupDir();
  const p = path.join(BACKUP_PATH, filename);
  fs.writeFileSync(p, JSON.stringify(data, null, 2), 'utf8');
  console.log('Snapshot written to', p);
}

module.exports = { createSnapshot };
