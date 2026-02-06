import { createApp } from "vue";
import { createPinia } from "pinia";
import router from "./router";

// 导入全局样式
import "@/styles/global.scss";

import App from "./App.vue";

const app = createApp(App);
const pinia = createPinia();

app.use(pinia);
app.use(router);
app.mount("#app");
