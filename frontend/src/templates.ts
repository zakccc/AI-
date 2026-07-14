/** 岗位需求模板 */

export const JD_TEMPLATES: Record<string, { label: string; content: string }> = {
  python: {
    label: "Python 后端",
    content: `招聘：后端开发工程师（Python）
岗位职责：
1. 负责业务服务设计与开发，保障接口稳定高可用
2. 参与系统性能优化、缓存与数据库设计
任职要求：
1. 本科及以上学历，3年以上 Python 后端开发经验
2. 熟悉 FastAPI / Django / Flask，掌握 MySQL、Redis
3. 了解 Docker、微服务、Linux、Git
4. 有 NLP 或数据分析相关项目经验优先`,
  },
  data: {
    label: "数据分析",
    content: `招聘：数据分析师
岗位职责：
1. 负责业务指标体系搭建与数据分析
2. 支持产品与运营决策，输出分析报告
任职要求：
1. 本科及以上，2年以上数据分析经验
2. 熟练 SQL、Python、Excel，掌握可视化工具
3. 具备统计分析与业务洞察能力
4. 有互联网/电商业务经验优先`,
  },
  frontend: {
    label: "前端开发",
    content: `招聘：前端开发工程师
岗位职责：
1. 负责 Web 产品页面开发与交互实现
2. 与设计、后端协作完成需求落地
任职要求：
1. 本科及以上，2年以上前端经验
2. 熟悉 JavaScript / TypeScript、React 或 Vue
3. 了解工程化、性能优化与浏览器兼容
4. 有组件库或低代码相关经验优先`,
  },
  java: {
    label: "Java 后端",
    content: `招聘：Java 后端开发工程师
岗位职责：
1. 负责核心业务系统服务开发与维护
2. 参与高并发、分布式系统设计
任职要求：
1. 本科及以上，3年以上 Java 开发经验
2. 熟悉 Spring Boot / Cloud、MySQL、Redis
3. 了解消息队列、微服务与容器化
4. 具备良好代码规范与文档习惯`,
  },
};
