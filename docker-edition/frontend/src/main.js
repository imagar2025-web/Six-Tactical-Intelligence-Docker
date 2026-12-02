import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Panel from './Panel.vue'
import './style.css'

const routes = ['', 'import', 'processing', 'analytics', 'status'].map(path => ({ path: `/${path}`, component: Panel }))
createApp(App).use(createRouter({ history: createWebHistory(), routes })).mount('#app')
