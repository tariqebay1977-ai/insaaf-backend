# 🇵🇰 INSAAF Backend — Django REST API

Production-ready Django backend for the INSAAF app.
Supports millions of users via PostgreSQL + Redis + Celery + WebSockets.

---

## 🗂 Project Structure

```
insaaf_backend/
├── manage.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example               ← Copy to .env and fill in
│
├── insaaf_backend/            ← Django project config
│   ├── settings.py
│   ├── urls.py                ← Root URL router
│   ├── asgi.py                ← HTTP + WebSocket (Daphne)
│   ├── celery.py              ← Async task queue
│   ├── pagination.py          ← Cursor pagination for feeds
│   ├── permissions.py         ← Shared permission classes
│   └── exceptions.py         ← Unified error responses
│
└── apps/
    ├── users/                 ← Auth, profiles, follow, block, mute
    ├── posts/                 ← Feed, posts, likes, reposts, bookmarks
    ├── notifications/         ← Real-time push via WebSocket + Celery
    ├── messages/              ← Real-time DMs via WebSocket
    └── polls/                 ← Create polls, vote, view results
```

---

## 🚀 Quick Start (with Docker — easiest)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed

### 1. Setup environment
```bash
cd insaaf_backend
cp .env.example .env
# Edit .env — you only NEED to change SECRET_KEY for local dev
```

### 2. Start everything
```bash
docker-compose up --build
```

This starts PostgreSQL, Redis, Django API, Celery worker, and Celery beat all at once.

### 3. Create admin user
```bash
docker-compose exec api python manage.py createsuperuser
```

### 4. Access
| Service       | URL |
|---------------|-----|
| API           | http://localhost:8000/api/v1/ |
| Admin panel   | http://localhost:8000/admin/ |
| WebSocket DMs | ws://localhost:8000/ws/messages/<conv_id>/?token=<jwt> |
| WebSocket Notifs | ws://localhost:8000/ws/notifications/?token=<jwt> |

---

## 🖥 Quick Start (without Docker)

### Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Redis 7+

### 1. Create virtual environment
```bash
cd insaaf_backend
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

### 2. Setup .env
```bash
cp .env.example .env
# Edit .env with your DB credentials
```

### 3. Create PostgreSQL database
```sql
-- Run in psql
CREATE USER insaaf_user WITH PASSWORD 'yourpassword';
CREATE DATABASE insaaf_db OWNER insaaf_user;
GRANT ALL PRIVILEGES ON DATABASE insaaf_db TO insaaf_user;
```

### 4. Run migrations and start
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

### 5. Start Celery (separate terminal)
```bash
celery -A insaaf_backend worker -l info
```

### 6. Start Redis (separate terminal or as service)
```bash
redis-server
```

---

## 📡 Complete API Reference

All endpoints require `Authorization: Bearer <access_token>` header
unless marked **[Public]**.

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register/` | Register **[Public]** |
| POST | `/api/v1/auth/login/` | Login, returns tokens **[Public]** |
| POST | `/api/v1/auth/logout/` | Blacklist refresh token |
| POST | `/api/v1/auth/refresh/` | Refresh access token **[Public]** |
| POST | `/api/v1/auth/password/` | Change password |

### Users
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/PATCH | `/api/v1/users/me/` | Get / update own profile |
| GET | `/api/v1/users/search/?q=imran` | Search users |
| GET | `/api/v1/users/<username>/` | Get public profile |
| POST | `/api/v1/users/<username>/follow/` | Follow / unfollow toggle |
| POST | `/api/v1/users/<username>/block/` | Block / unblock toggle |
| POST | `/api/v1/users/<username>/mute/` | Mute / unmute toggle |
| GET | `/api/v1/users/<username>/followers/` | Followers list |
| GET | `/api/v1/users/<username>/following/` | Following list |

### Posts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/posts/feed/?type=for_you` | Main feed (cursor paginated) |
| GET | `/api/v1/posts/feed/?type=following` | Following feed |
| POST | `/api/v1/posts/` | Create post (text + media) |
| GET | `/api/v1/posts/<id>/` | Get single post |
| DELETE | `/api/v1/posts/<id>/` | Delete own post |
| GET | `/api/v1/posts/<id>/replies/` | Get replies |
| POST | `/api/v1/posts/<id>/like/` | Like / unlike toggle |
| POST | `/api/v1/posts/<id>/repost/` | Repost / un-repost toggle |
| POST | `/api/v1/posts/<id>/bookmark/` | Bookmark toggle |
| POST | `/api/v1/posts/<id>/report/` | Report post |
| GET | `/api/v1/posts/bookmarks/` | My bookmarks |
| GET | `/api/v1/posts/user/<username>/` | User's posts |
| GET | `/api/v1/posts/search/?q=pakistan` | Search posts |
| GET | `/api/v1/posts/trending/` | Trending hashtags |

### Notifications
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/notifications/` | All notifications |
| GET | `/api/v1/notifications/?type=mentions` | Filter by type |
| GET | `/api/v1/notifications/unread/` | Unread count |
| POST | `/api/v1/notifications/read-all/` | Mark all read |
| POST | `/api/v1/notifications/<id>/read/` | Mark one read |

### Messages
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/messages/list/` | All conversations |
| POST | `/api/v1/messages/` | Start conversation (body: `{username}`) |
| GET | `/api/v1/messages/unread/` | Total unread count |
| GET | `/api/v1/messages/<conv_id>/` | Message history |
| POST | `/api/v1/messages/<conv_id>/send/` | Send message (REST fallback) |
| DELETE | `/api/v1/messages/<conv_id>/<msg_id>/delete/` | Delete message |

### Polls
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/polls/` | All polls |
| POST | `/api/v1/polls/` | Create poll |
| GET | `/api/v1/polls/<id>/` | Single poll |
| POST | `/api/v1/polls/<id>/vote/` | Cast vote |
| DELETE | `/api/v1/polls/<id>/` | Delete own poll |

### WebSockets
| URL | Description |
|-----|-------------|
| `ws://host/ws/notifications/?token=<jwt>` | Real-time notifications |
| `ws://host/ws/messages/<conv_id>/?token=<jwt>` | Real-time DM chat |

---

## 📱 Connect Frontend to Backend

### Step 1 — Install AsyncStorage in your React Native app
```bash
cd InsaafApp
npx expo install @react-native-async-storage/async-storage
```

### Step 2 — Set the correct API URL in `src/services/api.js`

| Scenario | URL to use |
|----------|-----------|
| Android emulator | `http://10.0.2.2:8000/api/v1` |
| iOS simulator | `http://localhost:8000/api/v1` |
| Physical device (same WiFi) | `http://YOUR_COMPUTER_IP:8000/api/v1` |
| Production | `https://api.insaaf.app/api/v1` |

Find your computer's local IP:
- Mac: `ipconfig getifaddr en0`
- Windows: `ipconfig` → look for IPv4 Address

### Step 3 — Wire login into your Auth screen

```js
import { authAPI, saveTokens, saveUser, setLogoutHandler } from '../services/api';

// In your login handler:
const { data, error } = await authAPI.login(email, password);
if (data) {
  await saveTokens(data.access, data.refresh);
  await saveUser(data.user);
  // Navigate to main app
}

// Set logout handler once at app root (App.js):
setLogoutHandler(() => {
  clearSession();
  // Navigate to login screen
});
```

### Step 4 — Replace mock data with real API calls

**Home feed (HomeScreen.jsx):**
```js
import { postsAPI } from '../../services/api';

useEffect(() => {
  postsAPI.getFeed('for_you').then(({ data }) => {
    if (data?.results) setPosts(data.results);
  });
}, []);
```

**Like a post (PostCard.jsx):**
```js
import { postsAPI } from '../services/api';

const handleLike = async () => {
  const { data } = await postsAPI.like(post.id);
  if (data) setLiked(data.liked);
};
```

**Create post (ComposeModal.jsx):**
```js
import { postsAPI } from '../services/api';

const handlePost = async () => {
  const { data, error } = await postsAPI.createPost(text, mediaFiles);
  if (data) { addPost(data); onClose(); }
  if (error) Alert.alert('Error', error);
};
```

**Real-time notifications:**
```js
import { createNotificationSocket } from '../services/api';

useEffect(() => {
  let ws;
  createNotificationSocket((msg) => {
    if (msg.type === 'notification') addNotification(msg.notification);
    if (msg.type === 'unread_count') setBadge(msg.count);
  }).then(socket => { ws = socket; });
  return () => ws?.close();
}, []);
```

---

## 🗄 Why PostgreSQL + Redis?

| Need | Solution | Why |
|------|----------|-----|
| Store users, posts, follows | **PostgreSQL** | ACID transactions, complex queries, reliable at scale |
| Infinite scroll feed | **Cursor pagination** | Stable under high write load — no page shifting |
| Real-time notifications | **Redis + WebSockets** | Sub-millisecond pub/sub for millions of connections |
| Trending hashtags cache | **Redis** | Avoid expensive COUNT queries on every request |
| Async notifications/email | **Celery + Redis** | Non-blocking — likes/follows never slow down the API |
| Media (photos/videos) | **AWS S3** | Unlimited storage, CDN delivery worldwide |

**For 1M users you'll need:**
- PostgreSQL on a managed service (AWS RDS, Supabase, or Neon)
- Redis on ElastiCache or Upstash
- Django on AWS ECS / Railway / Render (at least 2 replicas)
- S3 bucket for media
- Cloudflare in front for DDoS protection + CDN

---

## 🔧 Environment Variables Reference

| Variable | Description | Example |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | `django-insecure-...` |
| `DEBUG` | Enable debug mode | `True` / `False` |
| `DB_NAME` | PostgreSQL database name | `insaaf_db` |
| `DB_USER` | PostgreSQL username | `insaaf_user` |
| `DB_PASSWORD` | PostgreSQL password | `yourpassword` |
| `DB_HOST` | PostgreSQL host | `localhost` or `db` (Docker) |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `AWS_ACCESS_KEY_ID` | AWS key for S3 | (production only) |
| `AWS_SECRET_ACCESS_KEY` | AWS secret for S3 | (production only) |
| `AWS_STORAGE_BUCKET_NAME` | S3 bucket name | `insaaf-media` |

---

## 🚢 Deploy to Production

### Recommended: Railway (easiest, free tier available)
```bash
npm install -g @railway/cli
railway login
railway init
railway add postgresql
railway add redis
railway up
```

### Or Render.com
1. Create a new Web Service → connect your GitHub repo
2. Set build command: `pip install -r requirements.txt`
3. Set start command: `daphne -b 0.0.0.0 -p $PORT insaaf_backend.asgi:application`
4. Add PostgreSQL and Redis as add-ons
5. Set all environment variables from `.env.example`
