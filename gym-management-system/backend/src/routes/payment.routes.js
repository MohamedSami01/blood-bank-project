const express = require('express');
const router = express.Router();
const paymentController = require('../controllers/payment.controller');
const { verifyToken, authorizeRoles } = require('../middleware/auth.middleware');
const { validateBody } = require('../middleware/validation.middleware');
const { createPaymentSchema } = require('../validation/payment.schema');
const { validateParamId, validateBodyObjectId } = require('../middleware/objectId.middleware');

// protect all payment routes to admin only
router.use(verifyToken, authorizeRoles('admin'));

router.post('/', validateBody(createPaymentSchema), validateBodyObjectId('memberId'), paymentController.create);
router.get('/', paymentController.list);
router.get('/:id', validateParamId('id'), paymentController.get);
router.delete('/:id', validateParamId('id'), paymentController.delete);

module.exports = router;
