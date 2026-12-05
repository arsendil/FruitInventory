# Fruit Inventory

Desktop ծրագիր մրգերի պահեստի համար։

## Տեխնոլոգիաներ

- Qt / QML / C++
- Python gRPC server
- Protocol Buffers
- PostgreSQL

## Կառուցվածք

- `client/` — Qt desktop ծրագիր
- `backend/` — Python server
- `proto/` — gRPC API պայմանագիր
- `docs/` — նախագծի փաստաթղթեր

## Backend-ի գործարկում

1. Ստեղծեք PostgreSQL database և լրացրեք `backend/.env`-ի `DB_*` արժեքները։
2. Տեղադրեք dependencies-ը՝ `pip install -r requirements.txt`։
3. Ստեղծեք աղյուսակները՝ `python -m app.init_db`։
4. Ստեղծեք առաջին օգտատիրոջը՝ `python -m app.create_user admin --role admin`։
5. Գործարկեք gRPC server-ը՝ `python -m app.server`։ Default հասցեն է `0.0.0.0:50051`։

Server-ը տրամադրում է `Login` և `Logout` gRPC մեթոդներ։ `Login`-ից ստացված token-ը
պետք է ուղարկել պաշտպանված հարցումների հետ՝
`authorization: Bearer <access_token>` metadata-ի միջոցով։ Token-ների raw արժեքները
database-ում չեն պահվում՝ միայն SHA-256 hash-երը:
