import api from "./index";

export const fileReviewApi = {
  /**
   * 获取项目分支列表
   */
  getBranches(projectId) {
    return api.get(`/projects/${projectId}/branches`);
  },

  /**
   * 获取文件树
   */
  getFileTree(projectId, params) {
    return api.get(`/projects/${projectId}/filetree`, { params });
  },

  /**
   * 审查文件（支持多个文件）
   */
  reviewFiles(projectId, data) {
    return api.post(`/projects/${projectId}/review/file`, data);
  },

  /**
   * 获取项目文件审查记录（历史记录）
   */
  getFileReviewLogs(projectId, params = {}) {
    return api.get(`/projects/${projectId}/file-review/logs`, { params });
  },
};
