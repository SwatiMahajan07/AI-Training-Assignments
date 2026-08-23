import { Page, Locator, expect } from '@playwright/test';

export class LoginPage {
  readonly page: Page;
  readonly username: Locator;
  readonly password: Locator;
  readonly loginBtn: Locator;
  readonly errorMsg: Locator;

  constructor(page: Page) {
    this.page = page;
    this.username = page.locator('#user-name');
    this.password = page.locator('#password');
    this.loginBtn = page.locator('#login-button');
    this.errorMsg = page.locator('[data-test="error"]');
  }

  async goto() {
    await this.page.goto('/');
  }

  async login(user: string, pass: string) {
    await this.username.fill(user);
    await this.password.fill(pass);
    await this.loginBtn.click();
  }
}

export class InventoryPage {
  readonly page: Page;
  readonly cartBadge: Locator;
  readonly cartLink: Locator;

  constructor(page: Page) {
    this.page = page;
    this.cartBadge = page.locator('.shopping_cart_badge');
    this.cartLink = page.locator('.shopping_cart_link');
  }

  addItemToCart(itemName: string) {
    // saucedemo generates add-to-cart button ids from the product name
    const slug = itemName.toLowerCase().replace(/\s+/g, '-');
    return this.page.locator(`#add-to-cart-${slug}`).click();
  }

  async goToCart() {
    await this.cartLink.click();
  }
}

export class CartPage {
  readonly page: Page;
  readonly checkoutBtn: Locator;

  constructor(page: Page) {
    this.page = page;
    this.checkoutBtn = page.locator('#checkout');
  }

  async goToCheckout() {
    await this.checkoutBtn.click();
  }
}

export class CheckoutStepOnePage {
  readonly page: Page;
  readonly firstName: Locator;
  readonly lastName: Locator;
  readonly postalCode: Locator;
  readonly continueBtn: Locator;
  readonly errorMsg: Locator;

  constructor(page: Page) {
    this.page = page;
    this.firstName = page.locator('#first-name');
    this.lastName = page.locator('#last-name');
    this.postalCode = page.locator('#postal-code');
    this.continueBtn = page.locator('#continue');
    this.errorMsg = page.locator('[data-test="error"]');
  }

  async fillInfo(first: string, last: string, zip: string) {
    if (first) await this.firstName.fill(first);
    if (last) await this.lastName.fill(last);
    if (zip) await this.postalCode.fill(zip);
    await this.continueBtn.click();
  }
}

export class CheckoutStepTwoPage {
  readonly page: Page;
  readonly finishBtn: Locator;

  constructor(page: Page) {
    this.page = page;
    this.finishBtn = page.locator('#finish');
  }

  async finish() {
    await this.finishBtn.click();
  }
}

export class CheckoutCompletePage {
  readonly page: Page;
  readonly completeHeader: Locator;

  constructor(page: Page) {
    this.page = page;
    this.completeHeader = page.locator('.complete-header');
  }

  async expectSuccess() {
    await expect(this.completeHeader).toHaveText('Thank you for your order!');
  }
}
