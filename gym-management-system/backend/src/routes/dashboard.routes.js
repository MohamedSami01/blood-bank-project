const express = require('express');
const router = express.Router();
const dashboardController = require('../controllers/dashboard.controller');
const { verifyToken, authorizeRoles } = require('../middleware/auth.middleware');

// allow admin and trainer
router.get('/stats', verifyToken, authorizeRoles('admin','trainer'), dashboardController.stats);
router.get('/revenue-monthly', verifyToken, authorizeRoles('admin','trainer'), dashboardController.revenueMonthly);
router.get('/expiring', verifyToken, authorizeRoles('admin','trainer'), dashboardController.expiring);

module.exports = router;
