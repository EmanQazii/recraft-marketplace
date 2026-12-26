import '../../core/utils/formatters.dart';

/// Copy for the seller's and craftsman's Insights screen.
abstract final class InsightsStrings {
  static const title = 'Insights';
  static const open = 'Insights';
  static const ranges = ['This Month', 'Last Month', '90 Days'];

  static String period(DateTime start, DateTime end) =>
      '${Formats.shortDate(start)} to ${Formats.shortDate(end)}, compared with the same number of '
      'days before';

  static const earnings = 'Your Earnings';
  static const commission = 'Commission to ReCraft';
  static const atAGlance = 'At a Glance';
  static const statement = 'Statement';
  static const download = 'Download';
  static const downloadStatement = 'Download Statement';
  static const chooseFormat = 'Download Statement';
  static const chooseFormatBody =
      'For the period on screen. Save it or send it from the share sheet.';
  static const pdf = 'PDF';
  static const pdfDetail = 'To read or print.';
  static const csv = 'CSV';
  static const csvDetail = 'For Excel or Google Sheets.';
  static const downloadFailed = 'The statement could not be downloaded. Try again.';

  static const noSalesTitle = 'No completed sales';
  static const noSalesBody = 'Sales show here, with what you earned and owe, once they complete.';
  static String more(int n) => '${Formats.count(n, 'more sale')} in the downloaded statement';

  static const sellerBest = 'Best-Selling Items';
  static const craftsmanBest = 'Products Sold';
  static const toCollect = 'Money Still to Collect';
  static String pieces(int n) => Formats.count(n, 'piece');
  static String orders(int n) => Formats.count(n, 'order');
  static String collect(int amount) => 'PKR ${Formats.grouped(amount)} to collect';

  static const loadFailed = 'Insights could not be loaded';
  static const retry = 'Try Again';

  // Changes against the previous period.
  static String up(String pct) => 'Up $pct';
  static String down(String pct) => 'Down $pct';
  static const same = 'Same as before';
  static const fresh = 'New this period';
  static const rightNow = 'Right now';
  static const noData = 'No data';
}
