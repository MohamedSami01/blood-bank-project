const express = require('express');
const router = express.Router();
const authController = require('../controllers/auth.controller');
const { verifyToken, authorizeRoles } = require('../middleware/auth.middleware');

// Register - Admin only
router.post('/register', verifyToken, authorizeRoles('admin'), authController.register);

// Login
router.post('/login', authController.login);

// Me
router.get('/me', verifyToken, authController.me);

module.exports = router;
