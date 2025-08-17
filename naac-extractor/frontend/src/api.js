import axios from "axios";

export const uploadPDF = async (file) => {
  const formData = new FormData();
  formData.append("file", file);
  return axios.post("http://localhost:8000/upload", formData);
};
