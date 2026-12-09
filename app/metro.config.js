// three.js ships a CommonJS build that calls Node's process.emitWarning, which does not exist on phones
// ("undefined is not a function"). Always use its ES module build, which works on the web and on phones.
const path = require('path');
const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);
const threeModule = path.join(__dirname, 'node_modules', 'three', 'build', 'three.module.js');
const upstream = config.resolver.resolveRequest;

config.resolver.resolveRequest = (context, moduleName, platform) => {
  if (moduleName === 'three') return { type: 'sourceFile', filePath: threeModule };
  return (upstream ?? context.resolveRequest)(context, moduleName, platform);
};

module.exports = config;
