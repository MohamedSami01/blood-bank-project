const express = require('express');
const router = express.Router();
const attendanceController = require('../controllers/attendance.controller');

const { verifyToken, authorizeRoles } = require('../middleware/auth.middleware');
const { validateBody } = require('../middleware/validation.middleware');
const { checkinSchema } = require('../validation/attendance.schema');
const { validateBodyObjectId } = require('../middleware/objectId.middleware');

// Only trainer and admin can mark attendance
router.post('/checkin', verifyToken, authorizeRoles('trainer','admin'), validateBody(checkinSchema), validateBodyObjectId('memberId'), attendanceController.checkin);

// QR checkin (scanned QR contains memberId). Requires trainer/admin token (scanner should be authenticated).
const { qrCheckinSchema } = require('../validation/qr.schema');
router.post('/checkin-qr', verifyToken, authorizeRoles('trainer','admin'), validateBody(qrCheckinSchema), attendanceController.checkinQr);

module.exports = router;
