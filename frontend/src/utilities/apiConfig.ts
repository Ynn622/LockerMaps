// API 配置文件

import { logger } from './logger';

// 由 .env 設定 VITE_API_PROD 來決定是否使用正式 API。
// 未設定時依 Vite 建置模式決定，讓 CI 預設使用正式 API。
const useProdApi = (import.meta.env.VITE_API_PROD ?? String(import.meta.env.PROD)) === 'true';

// VITE_API_PROD=true 時直連正式 API，false 時由 Vite 開發伺服器代理。
// 例如 /api/Locker 會轉送到 http://127.0.0.1:7860/Locker。
// 若要更改本機後端連接埠，請修改 frontend/vite.config.ts 的 server.proxy['/api/'].target。
export const API_BASE_URL = useProdApi ? 'https://lockermaps.onrender.com' : '/api';

/**
 * API 呼叫參數介面
 */
export interface CallApiOptions<TBody = any, TParams = Record<string, any>> {
    /** API 端點路徑 */
    url: string;

    /** HTTP 方法 */
    method?: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';

    /** Query Parameters */
    params?: TParams | null;

    /** Request Body */
    body?: TBody | null;

    /** HTTP Headers */
    headers?: HeadersInit;

    onHeaders?: (headers: Headers) => void;

    /** Logger 使用的函數名稱 */
    funcName?: string | (() => string);
}

/**
 * 通用 API 呼叫函數
 */
export async function callAPI<TResponse = any>(
    options: CallApiOptions
): Promise<TResponse> {
    const {
        url,
        method = 'GET',
        params = null,
        body = null,
        headers = { 'Content-Type': 'application/json' },
        onHeaders,
        funcName = 'callAPI'
    } = options;

    const resolvedFuncName =
        typeof funcName === 'function' ? funcName() : funcName;

    try {
        // 記錄 API 開始
        logger.func.start(resolvedFuncName, params ? [params] : []);

        // 構建完整 URL（若已含 http 則不加 base）
        let fullUrl: string = url.startsWith('http')
            ? url
            : `${API_BASE_URL}${url}`;

        // Query Params
        if (params) {
            const searchParams = new URLSearchParams();

            Object.entries(params).forEach(([key, value]) => {
                if (value !== null && value !== undefined) {
                    searchParams.append(key, String(value));
                }
            });

            const queryString = searchParams.toString();
            if (queryString) {
                fullUrl += (fullUrl.includes('?') ? '&' : '?') + queryString;
            }
        }

        // Fetch options
        const fetchOptions: RequestInit = {
            method,
            headers: {
                ...headers
            }
        };

        // Body
        if (body !== null && body !== undefined) {
            fetchOptions.body = JSON.stringify(body);
        }

        // 發送請求
        const response: Response = await fetch(fullUrl, fetchOptions);

        // HTTP Error
        if (!response.ok) {
            throw new Error(`HTTP ${response.status} ${response.statusText}`);
        }

        // JSON 解析
        const data: TResponse = await response.json();
        onHeaders?.(response.headers);

        // 成功記錄
        logger.func.success(resolvedFuncName, params ? [params] : []);

        return data;

    } catch (error) {
        // 錯誤記錄
        logger.func.error(resolvedFuncName, params ? [params] : []);
        logger.error(`${resolvedFuncName} API 錯誤:`, error);

        throw error;
    }
}
