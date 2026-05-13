const express = require('express');
const router = express.Router();
const memberController = require('../controllers/member.controller');
const { verifyToken, authorizeRoles } = require('../middleware/auth.middleware');
const { validateBody } = require('../middleware/validation.middleware');
const { createMemberSchema, updateMemberSchema } = require('../validation/member.schema');
const { validateParamId } = require('../middleware/objectId.middleware');

// protected routes
router.get('/', verifyToken, authorizeRoles('admin','trainer'), memberController.list);
router.get('/:id', verifyToken, authorizeRoles('admin','trainer'), validateParamId('id'), memberController.get);
router.post('/', verifyToken, authorizeRoles('admin'), validateBody(createMemberSchema), memberController.create);
router.put('/:id', verifyToken, authorizeRoles('admin'), validateParamId('id'), validateBody(updateMemberSchema), memberController.update);
// only admin can delete
router.delete('/:id', verifyToken, authorizeRoles('admin'), validateParamId('id'), memberController.delete);
// update subscription - admin only
router.patch('/:id/subscription', verifyToken, authorizeRoles('admin'), memberController.updateSubscription);

// QR generation endpoint (admin only)
router.get('/:id/qr', verifyToken, authorizeRoles('admin'), async (req, res, next) => {
  try{
    const { generateMemberQr } = require('../services/qr.service');
    const filename = await generateMemberQr(req.params.id);
    const url = `${req.protocol}://${req.get('host')}/qr/${filename}`;
    return res.json({ success: true, message: 'QR generated', data: { url, filename } });
  }catch(err){ return next(err) }
});

module.exports = router;
