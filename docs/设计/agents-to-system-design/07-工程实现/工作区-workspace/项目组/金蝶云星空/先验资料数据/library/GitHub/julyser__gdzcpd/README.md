# 固定资产管理系统

## 项目简介

固定资产管理系统是一个完整的资产管理解决方案，支持资产类别管理、资产卡片管理、资产领用、资产归还、资产维修、资产报废、资产盘点、资产调拨等功能。系统支持通过H5和PDA进行资产扫描盘点，并对接金蝶云星空ERP系统。

## 功能特性

- **资产类别管理**：支持资产类别的增删改查
- **资产卡片管理**：支持资产卡片的完整信息管理，包括基本信息、状态、位置等
- **资产领用归还**：支持资产的领用和归还操作
- **资产维修管理**：支持资产的维修申请和维修完成操作
- **资产报废管理**：支持资产的报废申请和记录管理
- **资产盘点**：支持通过H5扫描和PDA操作进行资产盘点
- **资产调拨**：支持资产在不同部门之间的调拨
- **金蝶云星空集成**：支持与金蝶云星空ERP系统的数据同步

## 技术栈

- **后端**：Node.js、Express、MySQL、Sequelize
- **前端**：Vue 3、Element Plus、Vue Router、Axios
- **其他**：JWT认证、RESTful API

## 系统要求

- Node.js 14.0+ 
- MySQL 5.7+ 
- npm 6.0+ 

## 安装配置

### 1. 克隆项目

```bash
git clone <项目地址>
cd gdzcpd
```

### 2. 安装后端依赖

```bash
npm install
```

### 3. 安装前端依赖

```bash
cd frontend
npm install
cd ..
```

### 4. 配置环境变量

复制 `.env.example` 文件为 `.env`，并根据实际情况修改配置：

```env
# 数据库配置
DB_HOST=localhost
DB_PORT=3306
DB_NAME=gdzcpd
DB_USER=root
DB_PASSWORD=your_mysql_password

# 服务器配置
PORT=3000

# 金蝶云星空配置
KINGDEE_APP_ID=your_kingdee_app_id
KINGDEE_APP_SECRET=your_kingdee_app_secret
KINGDEE_TENANT_ID=your_kingdee_tenant_id
KINGDEE_ACCOUNT_ID=your_kingdee_account_id
KINGDEE_BASE_URL=https://openapi.kingdee.com
```

### 5. 初始化数据库

首先确保MySQL服务已经启动，并且已经创建了名为 `gdzcpd` 的数据库。然后运行：

```bash
npm run init-db
```

这将创建数据库表结构并初始化基础数据。

## 启动系统

### 启动后端服务

```bash
npm start
# 或使用开发模式（支持热重载）
npm run dev
```

后端服务将在 `http://localhost:3000` 启动。

### 启动前端服务

```bash
cd frontend
npm run dev
```

前端服务将在 `http://localhost:5173` 启动。

## API接口

### 资产类别管理

- `GET /api/categories` - 获取所有资产类别
- `GET /api/categories/:id` - 获取单个资产类别
- `POST /api/categories` - 创建资产类别
- `PUT /api/categories/:id` - 更新资产类别
- `DELETE /api/categories/:id` - 删除资产类别

### 资产卡片管理

- `GET /api/cards` - 获取所有资产卡片
- `GET /api/cards/:id` - 获取单个资产卡片
- `GET /api/cards/barcode/:barcode` - 通过条码获取资产卡片
- `POST /api/cards` - 创建资产卡片
- `PUT /api/cards/:id` - 更新资产卡片
- `DELETE /api/cards/:id` - 删除资产卡片

### 资产领用管理

- `GET /api/use` - 获取所有领用记录
- `GET /api/use/:id` - 获取单个领用记录
- `POST /api/use` - 创建领用记录（资产领用）
- `PUT /api/use/:id` - 更新领用记录
- `DELETE /api/use/:id` - 删除领用记录
- `PUT /api/use/:id/return` - 资产归还

### 资产维修管理

- `GET /api/maintenance` - 获取所有维修记录
- `GET /api/maintenance/:id` - 获取单个维修记录
- `POST /api/maintenance` - 创建维修记录（维修申请）
- `PUT /api/maintenance/:id` - 更新维修记录
- `DELETE /api/maintenance/:id` - 删除维修记录
- `PUT /api/maintenance/:id/complete` - 完成维修

### 资产报废管理

- `GET /api/scrap` - 获取所有报废记录
- `GET /api/scrap/:id` - 获取单个报废记录
- `POST /api/scrap` - 创建报废记录（报废申请）
- `PUT /api/scrap/:id` - 更新报废记录
- `DELETE /api/scrap/:id` - 删除报废记录

### 资产盘点管理

- `GET /api/inventory` - 获取所有盘点记录
- `GET /api/inventory/:id` - 获取单个盘点记录
- `POST /api/inventory` - 创建盘点记录
- `PUT /api/inventory/:id` - 更新盘点记录
- `DELETE /api/inventory/:id` - 删除盘点记录
- `POST /api/inventory/scan` - 扫描资产（用于H5和PDA）

### 资产调拨管理

- `GET /api/transfer` - 获取所有调拨记录
- `GET /api/transfer/:id` - 获取单个调拨记录
- `POST /api/transfer` - 创建调拨记录
- `PUT /api/transfer/:id` - 更新调拨记录
- `DELETE /api/transfer/:id` - 删除调拨记录

### 金蝶云星空同步

- `POST /api/kingdee/init` - 初始化金蝶云星空连接
- `POST /api/kingdee/sync/asset/:assetId` - 同步单个资产到金蝶云星空
- `POST /api/kingdee/sync/asset` - 从金蝶云星空同步资产
- `POST /api/kingdee/sync/category/:categoryId` - 同步单个资产类别到金蝶云星空
- `POST /api/kingdee/sync/category` - 从金蝶云星空同步资产类别
- `POST /api/kingdee/sync/full` - 全量同步

## 项目结构

```
├── src/                  # 后端源代码
│   ├── config/           # 配置文件
│   ├── controllers/      # 控制器
│   ├── models/           # 数据模型
│   ├── routes/           # 路由
│   ├── services/         # 服务
│   ├── utils/            # 工具函数
│   └── app.js            # 应用入口
├── frontend/             # 前端源代码
│   ├── public/           # 静态资源
│   ├── src/              # 前端源代码
│   │   ├── assets/       # 资产文件
│   │   ├── components/   # 组件
│   │   ├── views/        # 页面
│   │   ├── api/          # API请求
│   │   ├── router/       # 路由
│   │   ├── utils/        # 工具函数
│   │   ├── App.vue       # 应用组件
│   │   └── main.js        # 前端入口
│   ├── index.html        # HTML模板
│   ├── package.json      # 前端依赖
│   └── vite.config.js    # Vite配置
├── .env                  # 环境变量
├── package.json          # 后端依赖
└── README.md             # 项目说明
```

## 注意事项

1. **数据库配置**：请确保MySQL服务已经启动，并且已经创建了名为 `gdzcpd` 的数据库。
2. **金蝶云星空配置**：需要在金蝶云星空开发者平台注册应用，获取AppId和AppSecret。
3. **资产扫描**：H5扫描功能需要在HTTPS环境下使用，或者在浏览器中开启摄像头权限。
4. **PDA操作**：PDA设备需要支持Web浏览器，并且能够访问系统的扫描接口。

## 许可证

MIT
