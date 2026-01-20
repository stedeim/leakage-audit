# Deployment Guide - LeakageAudit

## Quick Start with Docker Compose

The fastest way to deploy LeakageAudit is using Docker Compose:

```bash
# 1. Clone repository and navigate to directory
cd leakageaudit

# 2. Create .env file from template
cp .env.example .env

# 3. Generate secure secret
openssl rand -base64 32  # Use output for NEXTAUTH_SECRET

# 4. Update .env with production values

# 5. Start all services
docker-compose up -d

# 6. Wait for services to be healthy
docker-compose ps

# 7. Run database migrations
docker-compose exec app npx prisma migrate deploy

# 8. Seed database with demo data (optional)
docker-compose exec app npm run db:seed

# 9. Access application
# Open http://your-domain:3000
```

## Production Deployment Options

### Option 1: Docker Compose (Recommended for Small-Medium Scale)

**Pros:**
- Simple setup
- All services included
- Easy to manage
- Good for single-server deployments

**Cons:**
- Single point of failure
- Limited horizontal scaling
- Manual SSL/domain setup

**Steps:**
1. Follow Quick Start above
2. Set up reverse proxy (nginx/caddy) for SSL
3. Configure domain DNS
4. Set up automated backups for PostgreSQL and MinIO
5. Configure monitoring (optional)

### Option 2: Kubernetes

**Pros:**
- Highly scalable
- Self-healing
- Load balancing
- Enterprise-grade

**Cons:**
- More complex setup
- Requires K8s knowledge
- Higher resource overhead

**Steps:**
1. Create Kubernetes manifests (deployment, service, ingress)
2. Use managed PostgreSQL (RDS, Cloud SQL)
3. Use managed Redis (ElastiCache, Memorystore)
4. Use managed S3 (AWS S3, GCS)
5. Deploy with kubectl or Helm
6. Set up Ingress with cert-manager for SSL

### Option 3: Serverless (Vercel/Netlify + Managed Services)

**Pros:**
- Zero infrastructure management
- Auto-scaling
- Built-in CDN
- Easy SSL

**Cons:**
- Higher cost at scale
- Vendor lock-in
- Cold starts for workers

**Steps:**
1. Deploy Next.js app to Vercel
2. Use Vercel Postgres or external PostgreSQL
3. Use Upstash Redis
4. Use AWS S3 or Vercel Blob
5. Deploy worker as separate serverless function
6. Configure environment variables in Vercel dashboard

### Option 4: Traditional VPS (DigitalOcean, Linode, etc.)

**Pros:**
- Full control
- Cost-effective
- Simple architecture

**Cons:**
- Manual scaling
- More maintenance
- Need DevOps knowledge

**Steps:**
1. Provision VPS (2GB+ RAM recommended)
2. Install Docker and Docker Compose
3. Follow Docker Compose steps
4. Configure firewall (ufw)
5. Set up nginx as reverse proxy
6. Use Let's Encrypt for SSL
7. Configure automated backups

## Environment Variables for Production

### Critical Production Settings

```bash
# Security - MUST CHANGE
NEXTAUTH_SECRET="<generate-unique-secret>"
NEXTAUTH_URL="https://your-domain.com"

# Database - Use managed service or secure password
DATABASE_URL="postgresql://user:secure-password@db-host:5432/leakageaudit"

# Redis - Use managed service if available
REDIS_HOST="your-redis-host"
REDIS_PORT="6379"
REDIS_PASSWORD="secure-redis-password"

# S3 - Use production credentials
S3_ENDPOINT="https://s3.amazonaws.com"
S3_REGION="us-east-1"
S3_ACCESS_KEY_ID="<your-access-key>"
S3_SECRET_ACCESS_KEY="<your-secret-key>"
S3_BUCKET_NAME="leakageaudit-prod"
S3_USE_SSL="true"

# Application
NODE_ENV="production"
APP_NAME="LeakageAudit"
APP_URL="https://your-domain.com"
```

### Recommended Managed Services

**Database:**
- AWS RDS PostgreSQL
- Google Cloud SQL
- DigitalOcean Managed PostgreSQL
- Supabase

**Redis:**
- AWS ElastiCache
- Upstash
- Redis Labs
- DigitalOcean Managed Redis

**Object Storage:**
- AWS S3
- Google Cloud Storage
- DigitalOcean Spaces
- Cloudflare R2

## SSL/HTTPS Setup

### Option 1: Let's Encrypt with Nginx

```nginx
# /etc/nginx/sites-available/leakageaudit
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

```bash
# Install certbot and get certificate
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

### Option 2: Cloudflare

1. Point domain to Cloudflare
2. Enable "Full (Strict)" SSL mode
3. Use Cloudflare Origin Certificate
4. Configure WAF rules

## Database Backups

### Automated PostgreSQL Backups

```bash
# Create backup script
cat > /usr/local/bin/backup-db.sh << 'EOF'
#!/bin/bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/postgres"
BUCKET="s3://your-backup-bucket"

mkdir -p $BACKUP_DIR

# Create backup
docker-compose exec -T postgres pg_dump -U postgres leakageaudit | gzip > $BACKUP_DIR/leakageaudit_$TIMESTAMP.sql.gz

# Upload to S3 (optional)
aws s3 cp $BACKUP_DIR/leakageaudit_$TIMESTAMP.sql.gz $BUCKET/

# Keep only last 30 days locally
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete
EOF

chmod +x /usr/local/bin/backup-db.sh

# Add to crontab (daily at 2 AM)
echo "0 2 * * * /usr/local/bin/backup-db.sh" | crontab -
```

## Monitoring and Logging

### Basic Monitoring with Docker

```bash
# View logs
docker-compose logs -f app
docker-compose logs -f worker

# Monitor resources
docker stats
```

### Production Monitoring (Recommended)

1. **Application Monitoring:**
   - Sentry for error tracking
   - LogRocket for session replay
   - New Relic or DataDog

2. **Infrastructure Monitoring:**
   - Prometheus + Grafana
   - AWS CloudWatch
   - DigitalOcean Monitoring

3. **Uptime Monitoring:**
   - UptimeRobot
   - Pingdom
   - Better Uptime

## Performance Optimization

### Database Optimization

```sql
-- Create additional indexes for production
CREATE INDEX CONCURRENTLY idx_findings_org_status_date 
  ON findings(organization_id, status, created_at DESC);

CREATE INDEX CONCURRENTLY idx_invoices_org_vendor_date 
  ON invoices(organization_id, vendor_id, invoice_date DESC);

-- Enable query logging temporarily to identify slow queries
ALTER DATABASE leakageaudit SET log_min_duration_statement = 1000;

-- Analyze tables regularly
ANALYZE findings;
ANALYZE invoices;
ANALYZE contracts;
```

### Application Caching

Consider adding Redis caching for:
- Dashboard statistics (cache for 5 minutes)
- Finding lists (cache until new findings created)
- Contract rate tables (cache for 1 hour)

### CDN for Static Assets

Configure CDN for Next.js static files:
- Cloudflare
- AWS CloudFront
- Vercel Edge Network

## Scaling Strategy

### Vertical Scaling (Scale Up)
1. Increase server resources (CPU, RAM)
2. Upgrade database instance
3. Add more Redis memory

### Horizontal Scaling (Scale Out)
1. Deploy multiple app instances behind load balancer
2. Use managed PostgreSQL with read replicas
3. Distribute worker jobs across multiple instances
4. Implement Redis cluster for job queue

## Security Checklist

- [ ] Change all default passwords
- [ ] Use strong NEXTAUTH_SECRET
- [ ] Enable HTTPS/SSL
- [ ] Configure firewall rules
- [ ] Use managed database with encryption at rest
- [ ] Enable Redis AUTH
- [ ] Restrict S3 bucket access
- [ ] Set up automated backups
- [ ] Enable audit logging
- [ ] Configure rate limiting
- [ ] Set up security monitoring
- [ ] Regular dependency updates
- [ ] Implement IP whitelisting (optional)
- [ ] Enable 2FA for critical accounts

## Maintenance Tasks

### Daily
- Monitor error logs
- Check disk space
- Review system performance

### Weekly
- Review audit logs
- Check backup integrity
- Monitor database size

### Monthly
- Update dependencies (`npm audit fix`)
- Review and rotate logs
- Performance optimization review
- Security patch updates

### Quarterly
- Full security audit
- Disaster recovery drill
- Capacity planning review
- Cost optimization

## Troubleshooting

### App won't start
```bash
# Check logs
docker-compose logs app

# Common issues:
# - Database not ready: Wait and retry
# - Missing .env file: Copy from .env.example
# - Port already in use: Change port in docker-compose.yml
```

### Worker not processing jobs
```bash
# Check worker logs
docker-compose logs worker

# Verify Redis connection
docker-compose exec worker node -e "const Redis = require('ioredis'); const redis = new Redis({host:'redis'}); redis.ping().then(console.log)"

# Check job queue
docker-compose exec redis redis-cli KEYS "*"
```

### Database connection issues
```bash
# Test connection
docker-compose exec app npx prisma db pull

# Check PostgreSQL logs
docker-compose logs postgres

# Verify credentials in .env
```

### High memory usage
```bash
# Check container stats
docker stats

# Increase memory limits in docker-compose.yml
# Optimize queries and add indexes
# Enable connection pooling
```

## Support

For deployment issues:
1. Check logs first
2. Review this guide
3. Search GitHub issues
4. Contact support with logs and error messages

## Deployment Checklist

Before going live:

- [ ] All environment variables configured
- [ ] Database migrations run
- [ ] SSL certificate installed and working
- [ ] Backups configured and tested
- [ ] Monitoring enabled
- [ ] Security checklist completed
- [ ] Performance tested under load
- [ ] Disaster recovery plan documented
- [ ] Team trained on admin access
- [ ] Documentation updated with production URLs

---

**Remember:** Always test deployments in a staging environment before production!
