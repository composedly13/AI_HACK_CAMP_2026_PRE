# frontend/Dockerfile
FROM node:20-alpine

WORKDIR /app

# 부품 목록(package.json)을 먼저 복사하고 설치
COPY package.json package-lock.json* ./
RUN npm install

# 나머지 모든 코드 복사
COPY . .

# 5173 포트 개방
EXPOSE 5173

# 도커 환경에서 외부 접속이 가능하도록 --host 옵션 추가하여 실행
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]