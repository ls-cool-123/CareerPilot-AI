<template>
  <div id="app">
    <a-layout style="min-height: 100vh">
      <a-layout-header style="background: linear-gradient(135deg, #1677ff 0%, #0958d9 100%); padding: 0 50px; display: flex; align-items: center; justify-content: space-between;">
        <div style="color: white; font-size: 22px; font-weight: bold; display: flex; align-items: center; gap: 8px;">
          <span style="font-size: 28px;">🎯</span>
          CareerPilot AI
          <a-tag color="rgba(255,255,255,0.2)" style="color: white; border: none; font-size: 12px;">智能求职助手</a-tag>
        </div>
        <div style="display: flex; align-items: center; gap: 12px;">
          <template v-if="isLoggedIn">
            <a-button type="text" style="color: white;" @click="$router.push('/history')">
              📋 历史记录
            </a-button>
            <span style="color: rgba(255,255,255,0.85); font-size: 14px;">
              👤 {{ username }}
            </span>
            <a-button type="text" style="color: rgba(255,255,255,0.7);" @click="logout">
              退出
            </a-button>
          </template>
          <template v-else>
            <a-button type="text" style="color: white;" @click="$router.push('/login')">
              登录 / 注册
            </a-button>
          </template>
        </div>
      </a-layout-header>
      <a-layout-content>
        <router-view @login-success="onLoginSuccess" />
      </a-layout-content>
      <a-layout-footer style="text-align: center; background: #f5f5f5;">
        CareerPilot AI - 基于 LangGraph 的智能求职助手 &copy; 2025
      </a-layout-footer>
    </a-layout>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const isLoggedIn = ref(!!localStorage.getItem('token'))
const username = ref(localStorage.getItem('username') || '')

function onLoginSuccess() {
  isLoggedIn.value = true
  username.value = localStorage.getItem('username') || ''
}

function logout() {
  localStorage.removeItem('token')
  localStorage.removeItem('username')
  isLoggedIn.value = false
  username.value = ''
  router.push('/')
}

// 监听路由变化，同步登录状态
watch(() => router.currentRoute.value.path, () => {
  isLoggedIn.value = !!localStorage.getItem('token')
  username.value = localStorage.getItem('username') || ''
})
</script>

<style>
#app {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}
</style>
