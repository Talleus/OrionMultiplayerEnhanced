package orion.multiplayer
{
   import flash.utils.ByteArray;

   public final class MultiplayerProtocol
   {

      public static const MAGIC:uint = 1330793808;

      public static const PROTOCOL_VERSION:uint = 5;

      public static const MOD_VERSION:String = "1.0";

      public static const HEADER_SIZE:int = 24;

      public static const MAX_PAYLOAD:int = 32 * 1024 * 1024;

      public static const HELLO:int = 1;

      public static const WELCOME:int = 2;

      public static const REJECT:int = 3;

      public static const WORLD_INIT:int = 4;

      public static const WORLD_READY:int = 5;

      public static const PLAYER_JOIN:int = 6;

      public static const PLAYER_LEAVE:int = 7;

      public static const PLAYER_INPUT:int = 8;

      public static const SNAPSHOT:int = 9;

      public static const CREATURE_SPAWN:int = 10;

      public static const CREATURE_REMOVE:int = 11;

      public static const REQUEST_PLACE_BLOCK:int = 12;

      public static const REQUEST_REMOVE_BLOCK:int = 13;

      public static const REQUEST_PLACE_WALL:int = 14;

      public static const REQUEST_REMOVE_WALL:int = 15;

      public static const TILE_PATCH:int = 16;

      public static const DYNAMIC_WORLD_STATE:int = 17;

      public static const REQUEST_ITEM_PICKUP:int = 18;

      public static const INVENTORY_SYNC:int = 19;

      public static const REQUEST_ATTACK:int = 20;

      public static const PING:int = 21;

      public static const PONG:int = 22;

      public static const HOST_DISCONNECTED:int = 23;

      public static const ERROR:int = 24;

      public static const REQUEST_DROP_ITEM:int = 25;

      public static const REQUEST_INVENTORY_LAYOUT:int = 26;

      public static const REQUEST_CRAFT:int = 27;

      public static const REQUEST_REPAIR:int = 28;

      public static const REQUEST_SHOOT:int = 29;

      public static const PROJECTILE_SPAWN:int = 30;

      public static const REQUEST_CONSUME:int = 31;

      public static const REQUEST_CHEST_LAYOUT:int = 32;

      public static const REQUEST_TREASURE_OPEN:int = 33;

      public static const TREASURE_OPEN_RESULT:int = 34;

      public static const REQUEST_TILE_ACTION:int = 35;

      public static const REQUEST_BEGIN_DESTROY:int = 36;

      public static const CHAT:int = 100;

      public static const PVP_STATE:int = 101;

      public static const ADMIN_XP:int = 102;

      public static const PVP_DEATH:int = 103;

      public static const REQUEST_PVP_STATE:int = 104;

      public static const ADMIN_LEVEL:int = 105;

      public static const RETURN_TO_LOBBY:int = 106;

      public static const TYPING_STATE:int = 107;

      public static const XRAY_STATE:int = 108;

      public static const COMMAND_REQUEST:int = 109;

      public static const OP_STATE:int = 110;

      public static const ADMIN_TELEPORT:int = 111;

      public static const COMMAND_RESULT:int = 112;

      public static const INPUT_UP:int = 1;

      public static const INPUT_DOWN:int = 2;

      public static const INPUT_LEFT:int = 4;

      public static const INPUT_RIGHT:int = 8;

      public static const INPUT_JUMP:int = 16;

      public static function writeData(buffer:ByteArray, data:Object) : void
      {
         buffer.writeUTF(JSON.stringify(data));
      }

      public static function readData(buffer:ByteArray) : Object
      {
         var text:String = buffer.readUTF();
         if(text.length > 16384) throw new Error("OBJECT_TOO_LARGE");
         var depth:int = 0;
         var nodes:int = 0;
         var quoted:Boolean = false;
         var escaped:Boolean = false;
         for(var i:int = 0; i < text.length; i++)
         {
            var code:int = text.charCodeAt(i);
            if(quoted)
            {
               if(escaped) escaped = false;
               else if(code == 92) escaped = true;
               else if(code == 34) quoted = false;
            }
            else if(code == 34) quoted = true;
            else if(code == 91 || code == 123)
            {
               depth++;
               nodes++;
               if(depth > 12 || nodes > 512) throw new Error("OBJECT_COMPLEXITY");
            }
            else if(code == 93 || code == 125) depth--;
         }
         if(quoted || depth != 0) throw new Error("INVALID_OBJECT");
         return JSON.parse(text);
      }

      public static const MAX_PLAYERS:int = 4;
      public static const MAX_CONNECTIONS:int = 20;
      public static const HELLO_TIMEOUT:int = 8000;
      public static const CHAT_LENGTH:int = 400;

      public static function validPayload(type:int, size:int, fromClient:Boolean) : Boolean
      {
         if(size < 0 || size > MAX_PAYLOAD) return false;
         if(fromClient)
         {
            switch(type)
            {
               case HELLO: return size >= 6 && size <= 32768;
               case WORLD_READY: return size == 0;
               case PLAYER_INPUT: return size == 24;
               case REQUEST_PLACE_BLOCK: return size == 16;
               case REQUEST_BEGIN_DESTROY:
               case REQUEST_PLACE_WALL:
               case REQUEST_REPAIR:
               case REQUEST_DROP_ITEM: return size == 12;
               case REQUEST_REMOVE_BLOCK:
               case REQUEST_REMOVE_WALL:
               case REQUEST_CONSUME:
               case REQUEST_TREASURE_OPEN: return size == 8;
               case REQUEST_ITEM_PICKUP:
               case REQUEST_CRAFT: return size == 20;
               case REQUEST_ATTACK: return size == 4;
               case REQUEST_SHOOT: return size == 16;
               case REQUEST_TILE_ACTION: return size == 16;
               case REQUEST_PVP_STATE: return size == 1;
               case REQUEST_INVENTORY_LAYOUT: return size >= 5 && size <= 8192;
               case REQUEST_CHEST_LAYOUT: return size >= 21 && size <= 16384;
               case COMMAND_REQUEST: return size >= 3 && size <= 1538;
               case CHAT: return size >= 3 && size <= 1202;
               case TYPING_STATE: return size == 5;
               case PING:
               case PONG: return size == 4;
               default: return false;
            }
         }
         switch(type)
         {
            case WELCOME: return size == 8;
            case REJECT:
            case ERROR:
            case COMMAND_RESULT: return size >= 2 && size <= 4096;
            case WORLD_INIT:
            case DYNAMIC_WORLD_STATE: return size >= 4 && size <= MAX_PAYLOAD;
            case PLAYER_JOIN: return size >= 5 && size <= 32768;
            case PLAYER_LEAVE:
            case CREATURE_REMOVE:
            case PING:
            case PONG:
            case ADMIN_XP:
            case ADMIN_LEVEL: return size == 4;
            case SNAPSHOT:
            case TILE_PATCH: return size >= 4 && size <= 1024 * 1024;
            case CREATURE_SPAWN: return size >= 35 && size <= 1024;
            case PROJECTILE_SPAWN: return size >= 51 && size <= 1024;
            case INVENTORY_SYNC: return size >= 9 && size <= 16384;
            case TREASURE_OPEN_RESULT: return size >= 8 && size <= 1024;
            case CHAT: return size >= 2 && size <= 1400;
            case PVP_STATE:
            case TYPING_STATE:
            case XRAY_STATE:
            case OP_STATE: return size == 5;
            case ADMIN_TELEPORT: return size == 16;
            case HOST_DISCONNECTED:
            case PVP_DEATH:
            case RETURN_TO_LOBBY: return size == 0;
            default: return false;
         }
      }

      public function MultiplayerProtocol()
      {
         super();
      }
   }
}
