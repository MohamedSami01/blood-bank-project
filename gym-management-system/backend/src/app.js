// Minimal Express app entry (start here)
const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');
const helmet = require('helmet');
const cron = require('node-cron');
const { connectDB } = require('./config/db');
const { apiLimiter } = require('./middleware/rateLimit.middleware');
const backupService = require('./services/backup.service');

dotenv.config();
const app = express();
// security middlewares
app.use(helmet());
// CORS - allow from configured origin(s) in production, permissive in dev
const corsOptions = {};
if(process.env.CORS_ORIGIN){ corsOptions.origin = process.env.CORS_ORIGIN.split(','); }
app.use(cors(corsOptions));
app.use(express.json());

// rate limiting
app.use(apiLimiter);

const PORT = process.env.PORT || 5000;

// health route
app.get('/api/health', (req, res) => res.json({ status: 'ok' }));

// mount routes
const authRoutes = require('./routes/auth.routes');
const { authLimiter } = require('./middleware/rateLimit.middleware');
app.use('/api/auth', authLimiter, authRoutes);

// protected test route
const { verifyToken } = require('./middleware/auth.middleware');
app.get('/api/protected', verifyToken, (req, res) => {
  res.json({ message: 'protected data', user: { id: req.user.id, email: req.user.email, role: req.user.role } });
});

// members & attendance routes
const memberRoutes = require('./routes/member.routes');
const attendanceRoutes = require('./routes/attendance.routes');
app.use('/api/members', memberRoutes);
app.use('/api/attendance', attendanceRoutes);
const paymentRoutes = require('./routes/payment.routes');
app.use('/api/payments', paymentRoutes);

// system routes (backup/restore)
const systemRoutes = require('./routes/system.routes');
app.use('/api/system', systemRoutes);

// serve receipts directory
const path = require('path');
app.use('/receipts', express.static(path.join(__dirname, '..', 'receipts')));

// serve qr images
app.use('/qr', express.static(path.join(__dirname, '..', 'qr')));

// dashboard
const dashboardRoutes = require('./routes/dashboard.routes');
app.use('/api/dashboard', dashboardRoutes);

// error handler (centralized)
const { errorHandler } = require('./middleware/error.middleware');
app.use(errorHandler);

connectDB().then(() => {
  // schedule daily backup at 02:00 server time
  try{
    cron.schedule(process.env.BACKUP_CRON || '0 2 * * *', async () => {
      try{ const file = await backupService.runBackup(); console.log('Daily backup created:', file); }catch(err){ console.error('Backup failed', err); }
    });
  }catch(err){ console.warn('Failed to schedule backup cron:', err); }

  app.listen(PORT, () => console.log(`Server running on port ${PORT}`));
}).catch(err => {
  console.error('Failed to connect to DB', err);
  process.exit(1);
});
