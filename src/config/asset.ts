// public/ 파일 주소. 하위 경로(예: GitHub Pages의 /Myco-Kit/)에 올려도 맞게 찾는다.
export const asset = (path: string) => import.meta.env.BASE_URL.replace(/\/$/, '') + path;
