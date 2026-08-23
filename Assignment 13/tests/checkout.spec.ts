import { test, expect } from '@playwright/test';
import {
  LoginPage,
  InventoryPage,
  CartPage,
  CheckoutStepOnePage,
  CheckoutStepTwoPage,
  CheckoutCompletePage,
} from './pages';

const VALID_USER = 'standard_user';
const VALID_PASS = 'secret_sauce';
const LOCKED_USER = 'locked_out_user';
const ITEM_NAME = 'Sauce Labs Backpack';

test.describe('SauceDemo: login -> add to cart -> checkout', () => {
  test('Happy path: valid login, add item, complete checkout', async ({ page }) => {
    const login = new LoginPage(page);
    const inventory = new InventoryPage(page);
    const cart = new CartPage(page);
    const stepOne = new CheckoutStepOnePage(page);
    const stepTwo = new CheckoutStepTwoPage(page);
    const complete = new CheckoutCompletePage(page);

    await login.goto();
    await login.login(VALID_USER, VALID_PASS);
    await expect(page).toHaveURL(/inventory.html/);

    await inventory.addItemToCart(ITEM_NAME);
    await expect(inventory.cartBadge).toHaveText('1');

    await inventory.goToCart();
    await expect(page).toHaveURL(/cart.html/);

    await cart.goToCheckout();
    await expect(page).toHaveURL(/checkout-step-one.html/);

    await stepOne.fillInfo('Jane', 'Doe', '94107');
    await expect(page).toHaveURL(/checkout-step-two.html/);

    await stepTwo.finish();
    await expect(page).toHaveURL(/checkout-complete.html/);
    await complete.expectSuccess();
  });

  test('Negative path 1: invalid password is rejected at login', async ({ page }) => {
    const login = new LoginPage(page);

    await login.goto();
    await login.login(VALID_USER, 'wrong_password');

    await expect(login.errorMsg).toBeVisible();
    await expect(login.errorMsg).toContainText('Username and password do not match');
    // Still on the login page, never reached inventory
    await expect(page).toHaveURL('https://www.saucedemo.com/');
  });

  test('Negative path 2: locked_out_user cannot log in', async ({ page }) => {
    const login = new LoginPage(page);

    await login.goto();
    await login.login(LOCKED_USER, VALID_PASS);

    await expect(login.errorMsg).toBeVisible();
    await expect(login.errorMsg).toContainText('Sorry, this user has been locked out');
    await expect(page).toHaveURL('https://www.saucedemo.com/');
  });

  test('Negative path 3 (bonus): checkout blocked when required field is missing', async ({ page }) => {
    const login = new LoginPage(page);
    const inventory = new InventoryPage(page);
    const cart = new CartPage(page);
    const stepOne = new CheckoutStepOnePage(page);

    await login.goto();
    await login.login(VALID_USER, VALID_PASS);

    await inventory.addItemToCart(ITEM_NAME);
    await inventory.goToCart();
    await cart.goToCheckout();

    // Deliberately omit last name
    await stepOne.fillInfo('Jane', '', '94107');

    await expect(stepOne.errorMsg).toBeVisible();
    await expect(stepOne.errorMsg).toContainText('Last Name is required');
    // Still stuck on step one, checkout did not proceed
    await expect(page).toHaveURL(/checkout-step-one.html/);
  });
});
