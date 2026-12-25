import { APIRequestContext } from '@playwright/test';

export class ApiHelper {
  static async registerUser(request: APIRequestContext, payload: Record<string, any>) {
    const baseUrl = process.env.API_BASE_URL || 'http://localhost:8091';
    const response = await request.post(`${baseUrl}/users/register`, { data: payload });
    if (!response.ok()) {
      throw new Error(`API call failed (${response.status()}): ${await response.text()}`);
    }
    return response.json();
  }

  static async loginUser(request: APIRequestContext, payload: Record<string, any>) {
    const baseUrl = process.env.API_BASE_URL || 'http://localhost:8091';
    const response = await request.post(`${baseUrl}/users/login`, { data: payload });
    if (!response.ok()) {
      throw new Error(`API call failed (${response.status()}): ${await response.text()}`);
    }
    return response.json();
  }

  static async getProducts(request: APIRequestContext) {
    const baseUrl = process.env.API_BASE_URL || 'http://localhost:8091';
    const response = await request.get(`${baseUrl}/products`);
    if (!response.ok()) {
      throw new Error(`API call failed (${response.status()}): ${await response.text()}`);
    }
    return response.json();
  }
}
