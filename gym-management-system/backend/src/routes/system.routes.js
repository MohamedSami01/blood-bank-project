const express = require('express');
const router = express.Router();
const systemController = require('../controllers/system.controller');
const { verifyToken, authorizeRoles } = require('../middleware/auth.middleware');

// admin-only endpoints
router.post('/backup', verifyToken, authorizeRoles('admin'), systemController.createBackup);
router.get('/backups', verifyToken, authorizeRoles('admin'), systemController.listBackups);
router.post('/restore', verifyToken, authorizeRoles('admin'), systemController.restore);

module.exports = router;
