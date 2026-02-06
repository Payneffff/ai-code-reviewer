import { createApp } from "vue";
import { createPinia } from "pinia";
import router from "./router";

// 导入主题和全局样式
import "@/styles/element-plus.scss";
import "@/styles/global.scss";

import App from "./App.vue";

const app = createApp(App);
const pinia = createPinia();

app.use(pinia);
app.use(router);
app.mount("#app");
