<template>
  <div class="user-manual">
    <n-card title="用户手册" class="manual-card">
      <n-tabs type="line" animated>
        <n-tab-pane name="overview" tab="功能概览">
          <div class="manual-section">
            <n-alert type="info" style="margin-bottom: 20px">
              AI Code Reviewer 是一个智能代码审查助手，可以自动检查代码中的问题并提供改进建议。
            </n-alert>

            <h3>核心功能</h3>
            <n-grid :cols="3" :x-gap="16" :y-gap="16" style="margin-top: 12px">
              <n-grid-item>
                <n-card size="small" hoverable>
                  <template #header>
                    <n-icon :size="20" color="#18a058"><CheckmarkCircle /></n-icon>
                    <span style="margin-left: 8px">自动审查</span>
                  </template>
                  创建 MR 后自动审查代码，在 GitLab 评论中显示结果
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card size="small" hoverable>
                  <template #header>
                    <n-icon :size="20" color="#2080f0"><DocumentText /></n-icon>
                    <span style="margin-left: 8px">文件审查</span>
                  </template>
                  手动选择文件或粘贴代码进行审查
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card size="small" hoverable>
                  <template #header>
                    <n-icon :size="20" color="#f0a020"><Chatbubble /></n-icon>
                    <span style="margin-left: 8px">对话审查</span>
                  </template>
                  与 AI 对话，询问代码问题或获取建议
                </n-card>
              </n-grid-item>
            </n-grid>

            <h3 style="margin-top: 24px">审查能力</h3>
            <n-table :bordered="false" :single-line="false" size="small">
              <thead>
                <tr>
                  <th>类型</th>
                  <th>说明</th>
                  <th>示例</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><n-tag type="error" size="small">安全</n-tag></td>
                  <td>安全漏洞和风险</td>
                  <td>SQL 注入、硬编码密钥、XSS</td>
                </tr>
                <tr>
                  <td><n-tag type="warning" size="small">Bug</n-tag></td>
                  <td>可能导致程序错误</td>
                  <td>空指针、资源泄漏、类型错误</td>
                </tr>
                <tr>
                  <td><n-tag type="info" size="small">性能</n-tag></td>
                  <td>性能瓶颈</td>
                  <td>N+1 查询、循环中创建对象</td>
                </tr>
                <tr>
                  <td><n-tag size="small">代码异味</n-tag></td>
                  <td>代码质量问题</td>
                  <td>过长函数、重复代码、复杂条件</td>
                </tr>
                <tr>
                  <td><n-tag type="success" size="small">最佳实践</n-tag></td>
                  <td>改进建议</td>
                  <td>重构建议、设计模式推荐</td>
                </tr>
              </tbody>
            </n-table>

            <h3 style="margin-top: 24px">问题严重程度</h3>
            <n-space>
              <n-tag type="error" size="large">Critical</n-tag>
              <n-tag type="warning" size="large">High</n-tag>
              <n-tag type="info" size="large">Medium</n-tag>
              <n-tag size="large">Low</n-tag>
              <n-tag type="success" size="large">Info</n-tag>
            </n-space>
          </div>
        </n-tab-pane>

        <n-tab-pane name="auto-review" tab="自动审查">
          <div class="manual-section">
            <n-alert type="success" style="margin-bottom: 20px">
              自动审查是最常用的功能，只需在 GitLab 创建 Merge Request，AI 会自动审查并评论。
            </n-alert>

            <h3>使用步骤</h3>
            <n-steps vertical :current="-1">
              <n-step title="创建 Merge Request">
                <div class="step-content">
                  <p>在 GitLab 项目中创建一个 Merge Request（MR）</p>
                </div>
              </n-step>
              <n-step title="等待审查">
                <div class="step-content">
                  <p>AI 会自动审查 MR 中的代码变更，通常需要几秒到几十秒</p>
                </div>
              </n-step>
              <n-step title="查看结果">
                <div class="step-content">
                  <p>审查完成后，结果会显示在 MR 的评论区域：</p>
                  <n-ul>
                    <n-li>每个问题会评论在对应的代码行</n-li>
                    <n-li>包含问题描述、严重程度、修改建议</n-li>
                  </n-ul>
                </div>
              </n-step>
              <n-step title="处理问题">
                <div class="step-content">
                  <p>根据 AI 的建议修改代码，或者标记为误报</p>
                </div>
              </n-step>
            </n-steps>

            <n-divider />

            <h3>查看审查历史</h3>
            <n-ol>
              <n-li>点击顶部菜单 <strong>"审查日志"</strong></n-li>
              <n-li>查看所有历史审查记录</n-li>
              <n-li>点击记录查看详细报告</n-li>
            </n-ol>
          </div>
        </n-tab-pane>

        <n-tab-pane name="file-review" tab="文件审查">
          <div class="manual-section">
            <n-alert type="info" style="margin-bottom: 20px">
              文件审查适用于：审查未提交的代码、审查特定文件、获取代码改进建议。
            </n-alert>

            <h3>使用步骤</h3>
            <n-steps vertical :current="-1">
              <n-step title="进入项目">
                <div class="step-content">
                  <p>点击 <strong>"仪表盘"</strong> → 找到项目 → 点击项目名称进入详情</p>
                </div>
              </n-step>
              <n-step title="选择文件审查">
                <div class="step-content">
                  <p>点击 <strong>"文件审查"</strong> 标签页</p>
                </div>
              </n-step>
              <n-step title="选择审查方式">
                <div class="step-content">
                  <n-grid :cols="2" :x-gap="16">
                    <n-grid-item>
                      <n-card size="small" title="选择文件">
                        从 GitLab 仓库中选择已有文件进行审查
                      </n-card>
                    </n-grid-item>
                    <n-grid-item>
                      <n-card size="small" title="粘贴代码">
                        直接粘贴代码片段进行审查
                      </n-card>
                    </n-grid-item>
                  </n-grid>
                </div>
              </n-step>
              <n-step title="开始审查">
                <div class="step-content">
                  <p>点击 <n-button size="tiny" type="primary">开始审查</n-button> 按钮，等待 AI 分析</p>
                </div>
              </n-step>
              <n-step title="查看结果">
                <div class="step-content">
                  <p>审查结果会显示在页面下方，包含：</p>
                  <n-ul>
                    <n-li>问题列表及严重程度</n-li>
                    <n-li>具体代码位置</n-li>
                    <n-li>修改建议</n-li>
                  </n-ul>
                </div>
              </n-step>
            </n-steps>
          </div>
        </n-tab-pane>

        <n-tab-pane name="chat-review" tab="对话审查">
          <div class="manual-section">
            <n-alert type="info" style="margin-bottom: 20px">
              对话审查是与 AI 进行交互式对话，适合询问具体问题、获取代码建议、讨论技术方案。
            </n-alert>

            <h3>使用步骤</h3>
            <n-steps vertical :current="-1">
              <n-step title="进入对话审查">
                <div class="step-content">
                  <p>项目详情页 → 点击 <strong>"对话审查"</strong> 标签页</p>
                </div>
              </n-step>
              <n-step title="输入问题">
                <div class="step-content">
                  <p>在输入框中输入你的问题或代码，例如：</p>
                  <n-ul>
                    <n-li>"这段代码有什么问题？"</n-li>
                    <n-li>"如何优化这个函数的性能？"</n-li>
                    <n-li>"这个 SQL 语句有注入风险吗？"</n-li>
                  </n-ul>
                </div>
              </n-step>
              <n-step title="查看回复">
                <div class="step-content">
                  <p>AI 会回复你的问题，你可以继续追问</p>
                </div>
              </n-step>
            </n-steps>

            <n-divider />

            <h3>使用技巧</h3>
            <n-ul>
              <n-li><strong>提供上下文</strong>：粘贴相关代码片段，AI 能给出更准确的建议</n-li>
              <n-li><strong>追问细节</strong>：如果回答不够详细，可以继续追问</n-li>
              <n-li><strong>请求示例</strong>：让 AI 提供修改后的代码示例</n-li>
            </n-ul>
          </div>
        </n-tab-pane>

        <n-tab-pane name="issues" tab="问题管理">
          <div class="manual-section">
            <h3>问题列表</h3>
            <p>点击顶部菜单 <strong>"问题列表"</strong> 可以查看所有审查发现的问题。</p>

            <n-table :bordered="false" :single-line="false" size="small" style="margin-top: 12px">
              <thead>
                <tr>
                  <th>字段</th>
                  <th>说明</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>严重程度</td>
                  <td>Critical / High / Medium / Low / Info</td>
                </tr>
                <tr>
                  <td>问题类型</td>
                  <td>安全 / Bug / 性能 / 代码异味 / 最佳实践</td>
                </tr>
                <tr>
                  <td>文件位置</td>
                  <td>问题所在的文件和行号</td>
                </tr>
                <tr>
                  <td>状态</td>
                  <td>待处理 / 已处理 / 误报</td>
                </tr>
              </tbody>
            </n-table>

            <n-divider />

            <h3>标记误报</h3>
            <p>如果 AI 的判断不准确，可以标记为误报：</p>
            <n-ol>
              <n-li>在问题列表中找到对应问题</n-li>
              <n-li>点击 <n-button size="tiny" type="warning">标记误报</n-button> 按钮</n-li>
              <n-li>系统会自动学习，下次不再报告类似问题</n-li>
            </n-ol>

            <n-alert type="success" style="margin-top: 12px">
              标记误报后，系统会自动生成规则，未来审查时会自动过滤相同类型的问题。
            </n-alert>
          </div>
        </n-tab-pane>

        <n-tab-pane name="statistics" tab="统计报表">
          <div class="manual-section">
            <h3>数据统计</h3>
            <p>点击顶部菜单 <strong>"数据统计"</strong> 查看审查趋势和统计数据。</p>

            <n-grid :cols="2" :x-gap="16" :y-gap="16" style="margin-top: 12px">
              <n-grid-item>
                <n-card size="small" title="审查趋势">
                  查看每日/每周/每月的审查数量变化
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card size="small" title="问题分布">
                  按类型、严重程度统计问题分布
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card size="small" title="项目排行">
                  各项目的审查数量和问题数量排名
                </n-card>
              </n-grid-item>
              <n-grid-item>
                <n-card size="small" title="团队效能">
                  团队成员的代码质量评分
                </n-card>
              </n-grid-item>
            </n-grid>

            <n-divider />

            <h3>报告中心</h3>
            <p>点击顶部菜单 <strong>"报告中心"</strong> 查看和导出审查报告。</p>
            <n-ul>
              <n-li>查看历史生成的报告</n-li>
              <n-li>导出 PDF 或 Excel 格式</n-li>
              <n-li>定时生成周期性报告</n-li>
            </n-ul>
          </div>
        </n-tab-pane>

        <n-tab-pane name="faq" tab="常见问题">
          <div class="manual-section">
            <n-collapse>
              <n-collapse-item title="为什么 MR 没有收到审查评论？" name="no-review">
                <div class="faq-answer">
                  <n-ol>
                    <n-li>检查 Webhook 是否配置正确（需要管理员配置）</n-li>
                    <n-li>检查 MR 是否有代码变更（空 MR 不会审查）</n-li>
                    <n-li>查看审查日志是否有记录</n-li>
                  </n-ol>
                </div>
              </n-collapse-item>
              <n-collapse-item title="如何关闭某个项目的自动审查？" name="disable">
                <div class="faq-answer">
                  <p>联系管理员在"审查策略"中配置项目规则。</p>
                </div>
              </n-collapse-item>
              <n-collapse-item title="AI 的建议不准确怎么办？" name="inaccurate">
                <div class="faq-answer">
                  <n-ol>
                    <n-li>可以标记为误报，系统会自动学习</n-li>
                    <n-li>在对话审查中询问更多细节</n-li>
                    <n-li>联系管理员调整审查规则</n-li>
                  </n-ol>
                </div>
              </n-collapse-item>
              <n-collapse-item title="如何查看某个项目的审查历史？" name="history">
                <div class="faq-answer">
                  <n-ol>
                    <n-li>进入"审查日志"页面</n-li>
                    <n-li>使用项目筛选器选择目标项目</n-li>
                    <n-li>或直接在仪表盘点击项目卡片进入详情</n-li>
                  </n-ol>
                </div>
              </n-collapse-item>
              <n-collapse-item title="审查结果中的严重程度是什么意思？" name="severity">
                <div class="faq-answer">
                  <n-table :bordered="false" size="small">
                    <tbody>
                      <tr><td><n-tag type="error">Critical</n-tag></td><td>严重安全漏洞，必须立即修复</td></tr>
                      <tr><td><n-tag type="warning">High</n-tag></td><td>高风险问题，建议尽快修复</td></tr>
                      <tr><td><n-tag type="info">Medium</n-tag></td><td>中等问题，应该修复</td></tr>
                      <tr><td><n-tag>Low</n-tag></td><td>低风险问题，可选修复</td></tr>
                      <tr><td><n-tag type="success">Info</n-tag></td><td>建议信息，供参考</td></tr>
                    </tbody>
                  </n-table>
                </div>
              </n-collapse-item>
            </n-collapse>
          </div>
        </n-tab-pane>
      </n-tabs>
    </n-card>
  </div>
</template>

<script setup>
import { CheckmarkCircle, DocumentText, Chatbubble } from '@vicons/ionicons5'
</script>

<style scoped>
.user-manual {
  max-width: 1200px;
  margin: 0 auto;
}

.manual-card {
  min-height: calc(100vh - 120px);
}

.manual-section {
  padding: 16px 0;
}

.manual-section h3 {
  margin-bottom: 12px;
  margin-top: 0;
  color: #374151;
}

.manual-section p {
  margin-bottom: 8px;
  line-height: 1.6;
}

.step-content {
  padding: 8px 0;
}

.step-content code {
  background: #f3f4f6;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  color: #e11d48;
}

.faq-answer {
  padding: 8px 0;
}
</style>
