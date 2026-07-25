<template>
  <div class="login-container">
    <div class="login-card-wrapper">
      <a-card class="login-card" :bordered="false">
        <div class="login-header">
          <span style="font-size: 48px;">🎯</span>
          <h2>CareerPilot AI</h2>
          <p>智能求职助手</p>
        </div>

        <a-tabs v-model:activeKey="activeTab" centered>
          <a-tab-pane key="login" tab="登录">
            <a-form :model="loginForm" layout="vertical" @finish="handleLogin">
              <a-form-item label="用户名" name="username" :rules="[{ required: true, message: '请输入用户名' }]">
                <a-input v-model:value="loginForm.username" placeholder="请输入用户名" size="large" />
              </a-form-item>
              <a-form-item label="密码" name="password" :rules="[{ required: true, message: '请输入密码' }]">
                <a-input-password v-model:value="loginForm.password" placeholder="请输入密码" size="large" />
              </a-form-item>
              <a-form-item>
                <a-button type="primary" html-type="submit" :loading="loading" block size="large">
                  登 录
                </a-button>
              </a-form-item>
            </a-form>
          </a-tab-pane>

          <a-tab-pane key="register" tab="注册">
            <a-form :model="registerForm" layout="vertical" @finish="handleRegister">
              <a-form-item label="用户名" name="username" :rules="[{ required: true, min: 3, message: '用户名至少3个字符' }]">
                <a-input v-model:value="registerForm.username" placeholder="3-50个字符" size="large" />
              </a-form-item>
              <a-form-item label="邮箱" name="email" :rules="[{ required: true, type: 'email', message: '请输入有效邮箱' }]">
                <a-input v-model:value="registerForm.email" placeholder="your@email.com" size="large" />
              </a-form-item>
              <a-form-item label="密码" name="password" :rules="[{ required: true, min: 6, message: '密码至少6个字符' }]">
                <a-input-password v-model:value="registerForm.password" placeholder="至少6个字符" size="large" />
              </a-form-item>
              <a-form-item>
                <a-button type="primary" html-type="submit" :loading="loading" block size="large">
                  注 册
                </a-button>
              </a-form-item>
            </a-form>
          </a-tab-pane>
        </a-tabs>

        <div class="login-footer">
          <a-button type="link" @click="$router.push('/')">← 返回首页</a-button>
        </div>
      </a-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { login, register, getMe } from '@/services/api'

const router = useRouter()
const activeTab = ref('login')
const loading = ref(false)

const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({ username: '', email: '', password: '' })

async function handleLogin() {
  loading.value = true
  try {
    const result = await login(loginForm.username, loginForm.password)
    localStorage.setItem('token', result.access_token)
    localStorage.setItem('username', result.username)
    message.success(`欢迎回来，${result.username}！`)
    router.push('/')
  } catch (error: any) {
    message.error(error.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}

async function handleRegister() {
  loading.value = true
  try {
    const result = await register(registerForm.username, registerForm.email, registerForm.password)
    localStorage.setItem('token', result.access_token)
    localStorage.setItem('username', result.username)
    message.success(`注册成功，${result.username}！`)
    router.push('/')
  } catch (error: any) {
    message.error(error.response?.data?.detail || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #1677ff 0%, #0958d9 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}
.login-card-wrapper {
  width: 100%;
  max-width: 420px;
}
.login-card {
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}
.login-header {
  text-align: center;
  margin-bottom: 16px;
}
.login-header h2 {
  margin: 8px 0 4px;
  font-size: 24px;
  color: #333;
}
.login-header p {
  margin: 0;
  color: #999;
  font-size: 14px;
}
.login-footer {
  text-align: center;
  margin-top: 8px;
}
</style>
