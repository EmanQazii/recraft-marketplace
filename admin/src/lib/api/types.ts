import type { components } from "./schema";

/** Short names for the backend schemas (generated from docs/openapi.json by `npm run gen:api`). */
type S = components["schemas"];

export type Page<T> = { items: T[]; total: number; limit: number; offset: number };

export type User = S["UserOut"];
export type Overview = S["AdminOverviewOut"];
export type ApprovalItem = S["ApprovalItemOut"];
export type AdminProfile = S["AdminProfileOut"];
export type SellerProfile = S["SellerProfileOut"];
export type CraftsmanProfile = S["CraftsmanProfileOut"];
export type AdminUser = S["AdminUserOut"];
export type AdminLog = S["AdminLogOut"];
export type Setting = S["SettingOut"];
export type AdminListing = S["AdminListingOut"];
export type AdminListingDetail = S["AdminListingDetailOut"];
export type Listing = S["ListingOut"];
export type AdminProduct = S["AdminProductOut"];
export type AdminPortfolio = S["AdminPortfolioOut"];
export type AdminTemplate = S["AdminTemplateOut"];
export type AdminTemplateDetail = S["AdminTemplateDetail"];
export type PriceBaseline = S["PriceBaselineOut"];
export type PriceBaselineCreate = S["PriceBaselineCreate"];
export type PriceBaselineUpdate = S["PriceBaselineUpdate"];
export type RefreshOut = S["RefreshOut"];
export type Dispute = S["DisputeOut"];
export type DisputeDetail = S["DisputeDetailOut"];
export type DisputeResolveIn = S["DisputeResolveIn"];
export type Transport = S["TransportOut"];
export type TransportDetail = S["TransportDetailOut"];
export type TransportUpdateIn = S["TransportUpdateIn"];
export type AdminReview = S["AdminReviewOut"];
export type AdminReport = S["AdminReportOut"];
export type AdminConversation = S["AdminConversationOut"];
export type Message = S["MessageOut"];
export type Order = S["OrderOut"];
export type Job = S["JobOut"];
export type ImageOut = S["ImageOut"];
export type Pin = S["Pin"];
export type AdminOrderRow = S["AdminOrderRow"];
export type AdminRequestRow = S["AdminRequestRow"];
export type AdminJobRow = S["AdminJobRow"];
export type RequestOut = S["RequestOut"];
export type Invitation = S["InvitationOut"];
