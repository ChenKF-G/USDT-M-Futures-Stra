import api from "./http";

// ---------- 类型定义 ----------
export interface OrderCreate {
  strategy_id: number;
  symbol: string;
  side: "BUY" | "SELL";
  price: number;
  number: number;
  grid_index?: number | null;
  client_order_id?: string | null;
  parent_order_id?: number | null;
}

export interface OrderUpdate {
  status?: "NEW" | "PARTIALLY_FILLED" | "FILLED" | "CANCELED";
  filled_number?: number;
  client_order_id?: string;
  price?: number;
  number?: number;
}

export interface Order {
  id: number;
  strategy_id: number;
  symbol: string;
  side: string;
  price: number;
  number: number;
  filled_number: number;
  status: string;
  grid_index: number | null;
  client_order_id: string | null;
  parent_order_id: number | null;
  created_at: string;
  updated_at: string;
}

// 后端统一返回格式
interface ResponseModel<T> {
  code: number;
  message: string;
  data: T;
}

// ---------- API 函数 ----------
// 创建委托
export const createOrder = (data: OrderCreate) => {
  return api.post<ResponseModel<Order>>("/trades/create_order", data);
};

// 修改委托（状态或其他字段）
export const updateOrder = (orderId: number, data: OrderUpdate) => {
  return api.post<ResponseModel<Order>>(`/trades/update_order/${orderId}`, data);
};

// 获取单个委托
export const getOrder = (orderId: number) => {
  return api.get<ResponseModel<Order>>(`/trades/orders/${orderId}`);
};

// 获取所有委托（支持分页和过滤）
export interface GetOrdersParams {
  skip?: number;           // 偏移量
  limit?: number;          // 每页数量（默认100，最大1000）
  strategy_id?: number;
  symbol?: string;
  status?: string;
  side?: string;
  grid_index?: number;
  parent_order_id?: number;
}

export const getOrders = (params?: GetOrdersParams) => {
  return api.get<ResponseModel<Order[]>>("/trades/orders", { params });
};