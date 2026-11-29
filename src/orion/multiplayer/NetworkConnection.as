package orion.multiplayer
{
   import flash.events.Event;
   import flash.events.IOErrorEvent;
   import flash.events.ProgressEvent;
   import flash.events.SecurityErrorEvent;
   import flash.events.TimerEvent;
   import flash.net.Socket;
   import flash.utils.ByteArray;
   import flash.utils.Endian;
   import flash.utils.Timer;
   import flash.utils.getTimer;
   import utils.Signal;

   public final class NetworkConnection
   {
      public var packetSignal:Signal = new Signal(NetworkPacket);
      public var closeSignal:Signal = new Signal(NetworkConnection);
      public var errorSignal:Signal = new Signal(String);
      public var authenticated:Boolean = false;
      public var worldPending:Boolean = false;
      public var worldReady:Boolean = false;
      private var _socket:Socket;
      private var _buffer:ByteArray = new ByteArray();
      private var _sequence:uint;
      private var _closed:Boolean;
      private var _serverSide:Boolean;
      private var _pump:Timer = new Timer(10);
      private var _watchdog:Timer = new Timer(1000);
      private var _created:int;
      private var _lastData:int;
      private var _lastHeartbeat:int;
      private var _frameStarted:int = 0;
      private var _rateTime:int;
      private var _lastReceivedSequence:uint = 0;
      private var _ratePackets:int = 0;
      private var _rateBytes:int = 0;
      private var _typeTimes:Object = {};
      private var _typeCounts:Object = {};
      private static const SAFE_CREATURE_TYPES:Array = [
         "orion.worlds.entities.mobs.ArmoredZombieEntity",
         "orion.worlds.entities.mobs.BigDogGuardEntity",
         "orion.worlds.entities.mobs.BigSpiderEntity",
         "orion.worlds.entities.mobs.ChickenEntity",
         "orion.worlds.entities.mobs.CoyoteEntity",
         "orion.worlds.entities.mobs.CoyoteGrayEntity",
         "orion.worlds.entities.mobs.DemonEntity",
         "orion.worlds.entities.mobs.EvilBigSpiderEntity",
         "orion.worlds.entities.mobs.FedBigSpiderEntity",
         "orion.worlds.entities.mobs.FedSpiderEntity",
         "orion.worlds.entities.mobs.FedTinySpiderEntity",
         "orion.worlds.entities.mobs.FenicEntity",
         "orion.worlds.entities.mobs.FireBlobEntity",
         "orion.worlds.entities.mobs.FireRobotEntity",
         "orion.worlds.entities.mobs.FireWormEntity",
         "orion.worlds.entities.mobs.FireZombieEntity",
         "orion.worlds.entities.mobs.FishEntity",
         "orion.worlds.entities.mobs.GnomeAlchemistEntity",
         "orion.worlds.entities.mobs.GnomeMinerEntity",
         "orion.worlds.entities.mobs.GnomeWarriorEntity",
         "orion.worlds.entities.mobs.HareEntity",
         "orion.worlds.entities.mobs.MadGnomeEntity",
         "orion.worlds.entities.mobs.MechanicalGolemEvilEntity",
         "orion.worlds.entities.mobs.MechanicalGolemGuardEntity",
         "orion.worlds.entities.mobs.MeduseEntity",
         "orion.worlds.entities.mobs.SheepEntity",
         "orion.worlds.entities.mobs.SkeletonArcherEntity",
         "orion.worlds.entities.mobs.SpiderEntity",
         "orion.worlds.entities.mobs.SpitZombieEntity",
         "orion.worlds.entities.mobs.StoneGolemEntity",
         "orion.worlds.entities.mobs.StoneGolemEvilEntity",
         "orion.worlds.entities.mobs.TinySpiderEntity",
         "orion.worlds.entities.mobs.ZombieEntity",
         "orion.worlds.entities.mobs.unique.UBigShadowSpiderEntity",
         "orion.worlds.entities.mobs.unique.UBigSpiderEntity",
         "orion.worlds.entities.mobs.unique.UGargoyleEntity",
         "orion.worlds.entities.mobs.unique.UGnomeEntity",
         "orion.worlds.entities.mobs.unique.UShadowZombieEntity",
         "orion.worlds.entities.mobs.unique.UStoneGolemEntity",
         "orion.worlds.entities.mobs.unique.UTransformerEntity",
         "orion.worlds.entities.mobs.unique.UZombieEntity",
         "orion.worlds.entities.mobs.unique.UfoEntity",
         "orion.worlds.entities.mobs.unique.UfoShadowEntity",
         "orion.worlds.entities.npc.NpcChickenEntity",
         "orion.worlds.entities.npc.NpcDwarfEntity",
         "orion.worlds.entities.npc.NpcMechanicEntity",
         "orion.worlds.entities.npc.NpcRobotEntity",
         "orion.worlds.entities.npc.NpcTraderEntity",
         "orion.worlds.entities.pets.PetBannyEntity",
         "orion.worlds.entities.pets.PetFenicEntity",
         "orion.worlds.entities.pets.PetPurpleEntity"
      ];
      private static const SAFE_PROJECTILE_TYPES:Array = [
         "orion.worlds.entities.projectiles.ArrowEntity",
         "orion.worlds.entities.projectiles.BlasterenergyEntity",
         "orion.worlds.entities.projectiles.BlasterpoweredenergyEntity",
         "orion.worlds.entities.projectiles.BoltEntity",
         "orion.worlds.entities.projectiles.BulletEntity",
         "orion.worlds.entities.projectiles.FlameEntity"
      ];

      public static function isAllowedCreatureClass(typeName:String) : Boolean
      {
         return SAFE_CREATURE_TYPES.indexOf(typeName) >= 0;
      }

      public static function isAllowedProjectileClass(typeName:String) : Boolean
      {
         return SAFE_PROJECTILE_TYPES.indexOf(typeName) >= 0;
      }

      public function NetworkConnection(socket:Socket, serverSide:Boolean = false)
      {
         super();
         this._socket = socket;
         this._serverSide = serverSide;
         this._buffer.endian = Endian.BIG_ENDIAN;
         this._created = this._lastData = this._rateTime = this._lastHeartbeat = getTimer();
         socket.addEventListener(ProgressEvent.SOCKET_DATA,this.onSocketData);
         socket.addEventListener(Event.CLOSE,this.onClose);
         socket.addEventListener(IOErrorEvent.IO_ERROR,this.onIOError);
         socket.addEventListener(SecurityErrorEvent.SECURITY_ERROR,this.onSecurityError);
         this._pump.addEventListener(TimerEvent.TIMER,this.pump);
         this._watchdog.addEventListener(TimerEvent.TIMER,this.watch);
         this._watchdog.start();
      }

      public function get socket() : Socket { return this._socket; }
      public function get connected() : Boolean { return !this._closed && this._socket != null && this._socket.connected; }
      public function get remoteAddress() : String
      {
         try { return this._socket == null ? "" : this._socket.remoteAddress; }
         catch(e:Error) { return ""; }
      }

      public function send(type:int, sender:int, payload:ByteArray = null) : void
      {
         if(!this.connected) return;
         if(this._serverSide && !this.authenticated && type != MultiplayerProtocol.WELCOME && type != MultiplayerProtocol.REJECT && type != MultiplayerProtocol.ERROR) { this.fail("SEND_BEFORE_HELLO"); return; }
         if(!this._serverSide && !this.authenticated && type != MultiplayerProtocol.HELLO) return;
         try
         {
            var size:int = payload == null ? 0 : payload.length;
            if(!MultiplayerProtocol.validPayload(type,size,!this._serverSide)) throw new Error("INVALID_OUTGOING_PACKET");
            if(this._socket.bytesPending > MultiplayerProtocol.MAX_PAYLOAD + 1048576) throw new Error("SLOW_RECEIVER");
            this._sequence++;
            if(this._sequence == 0) this._sequence = 1;
            var packet:NetworkPacket = new NetworkPacket(type,sender,this._sequence,payload,MultiplayerProtocol.PROTOCOL_VERSION);
            this._socket.writeBytes(packet.encode());
            this._socket.flush();
         }
         catch(e:Error) { this.fail("SEND_FAILED"); }
      }

      public function close() : void
      {
         if(this._closed) return;
         this._closed = true;
         this._pump.stop();
         this._watchdog.stop();
         this._pump.removeEventListener(TimerEvent.TIMER,this.pump);
         this._watchdog.removeEventListener(TimerEvent.TIMER,this.watch);
         this._socket.removeEventListener(ProgressEvent.SOCKET_DATA,this.onSocketData);
         this._socket.removeEventListener(Event.CLOSE,this.onClose);
         this._socket.removeEventListener(IOErrorEvent.IO_ERROR,this.onIOError);
         this._socket.removeEventListener(SecurityErrorEvent.SECURITY_ERROR,this.onSecurityError);
         this._buffer.clear();
         try { this._socket.close(); } catch(e:Error) { }
         this.closeSignal.dispatch(this);
      }

      private function fail(reason:String) : void
      {
         if(this._closed) return;
         try { this.errorSignal.dispatch(reason); }
         catch(ignored:Error) { }
         finally { this.close(); }
      }

      private function watch(event:TimerEvent) : void
      {
         var now:int = getTimer();
         if(!this.authenticated && now - this._created > MultiplayerProtocol.HELLO_TIMEOUT || now - this._lastData > 30000 || this._frameStarted != 0 && now - this._frameStarted > 15000)
         {
            this.fail("CONNECTION_TIMEOUT");
            return;
         }
         if(this.authenticated && now - this._lastHeartbeat >= 5000)
         {
            this._lastHeartbeat = now;
            var heartbeat:ByteArray = new ByteArray();
            heartbeat.writeInt(now);
            this.send(MultiplayerProtocol.PING,this._serverSide ? 1 : 0,heartbeat);
         }
      }

      private function onSocketData(event:ProgressEvent) : void
      {
         if(!this._closed && !this._pump.running) this._pump.start();
      }

      private function pump(event:TimerEvent) : void
      {
         if(this._closed) return;
         try
         {
            var incoming:int = Math.min(this._socket.bytesAvailable,65536);
            var cap:int = this._serverSide ? 262144 : MultiplayerProtocol.MAX_PAYLOAD + 65536;
            if(incoming > 0)
            {
               if(this._buffer.length + incoming > cap) throw new Error("BUFFER_LIMIT");
               this._socket.readBytes(this._buffer,this._buffer.length,incoming);
               this._lastData = getTimer();
            }
            this.parsePackets();
            if(!this._closed && this._socket.bytesAvailable == 0 && this._buffer.length == 0) this._pump.stop();
         }
         catch(e:Error) { this.fail("INVALID_PACKET"); }
      }

      private function permit(type:int, bytes:int) : Boolean
      {
         var now:int = getTimer();
         if(now - this._rateTime >= 1000) { this._rateTime = now; this._ratePackets = 0; this._rateBytes = 0; }
         this._ratePackets++;
         this._rateBytes += bytes;
         if(this._serverSide && (this._ratePackets > 240 || this._rateBytes > 262144)) return false;
         if(!this._serverSide && (this._ratePackets > 1000 || this._rateBytes > 40 * 1024 * 1024)) return false;
         if(this._typeTimes[type] === undefined || now - int(this._typeTimes[type]) >= 1000)
         { this._typeTimes[type] = now; this._typeCounts[type] = 0; }
         var limit:int = this._serverSide ? 40 : 256;
         if(type == MultiplayerProtocol.PLAYER_INPUT) limit = this._serverSide ? 90 : 512;
         else if(type == MultiplayerProtocol.HELLO || type == MultiplayerProtocol.WORLD_READY) limit = 2;
         else if(type == MultiplayerProtocol.CHAT || type == MultiplayerProtocol.COMMAND_REQUEST) limit = this._serverSide ? 5 : 30;
         else if(type == MultiplayerProtocol.TYPING_STATE) limit = this._serverSide ? 10 : 30;
         else if(type == MultiplayerProtocol.CREATURE_SPAWN) limit = this._serverSide ? 40 : 128;
         else if(type == MultiplayerProtocol.PROJECTILE_SPAWN) limit = this._serverSide ? 40 : 256;
         else if(type == MultiplayerProtocol.PING || type == MultiplayerProtocol.PONG) limit = 4;
         this._typeCounts[type] = int(this._typeCounts[type]) + 1;
         return int(this._typeCounts[type]) <= limit;
      }

      private function parsePackets() : void
      {
         this._buffer.position = 0;
         var processed:int = 0;
         var started:int = getTimer();
         while(!this._closed && this._buffer.bytesAvailable >= MultiplayerProtocol.HEADER_SIZE && processed < 32 && getTimer() - started < 8)
         {
            var offset:uint = this._buffer.position;
            if(this._buffer.readUnsignedInt() != MultiplayerProtocol.MAGIC) throw new Error("INVALID_MAGIC");
            var version:uint = this._buffer.readUnsignedInt();
            var type:int = this._buffer.readInt();
            var length:int = this._buffer.readInt();
            var sender:int = this._buffer.readInt();
            var sequence:uint = this._buffer.readUnsignedInt();
            if(version != MultiplayerProtocol.PROTOCOL_VERSION || !MultiplayerProtocol.validPayload(type,length,this._serverSide)) throw new Error("INVALID_HEADER");
            if(sequence == 0 || sequence <= this._lastReceivedSequence && !(this._lastReceivedSequence > 0xF0000000 && sequence < 0x0FFFFFFF)) throw new Error("INVALID_SEQUENCE");
            if(this._serverSide && !this.authenticated && type != MultiplayerProtocol.HELLO) throw new Error("HELLO_REQUIRED");
            if(this._serverSide && this.authenticated && type == MultiplayerProtocol.HELLO) throw new Error("DUPLICATE_HELLO");
            if(!this._serverSide && !this.authenticated && type != MultiplayerProtocol.WELCOME && type != MultiplayerProtocol.REJECT && type != MultiplayerProtocol.ERROR) throw new Error("WELCOME_REQUIRED");
            if(this._buffer.bytesAvailable < length)
            {
               this._buffer.position = offset;
               break;
            }
            this._lastReceivedSequence = sequence;
            if(!this.permit(type,length + MultiplayerProtocol.HEADER_SIZE)) throw new Error("RATE_LIMIT");
            var payload:ByteArray = new ByteArray();
            payload.endian = Endian.BIG_ENDIAN;
            if(length > 0) this._buffer.readBytes(payload,0,length);
            payload.position = 0;
            this._frameStarted = 0;
            this.packetSignal.dispatch(new NetworkPacket(type,sender,sequence,payload,version));
            processed++;
         }
         if(this._closed) return;
         if(this._buffer.position > 0)
         {
            var remaining:ByteArray = new ByteArray();
            remaining.endian = Endian.BIG_ENDIAN;
            if(this._buffer.bytesAvailable > 0) this._buffer.readBytes(remaining,0,this._buffer.bytesAvailable);
            this._buffer = remaining;
         }
         if(this._buffer.length == 0) this._frameStarted = 0;
         else if(this._frameStarted == 0) this._frameStarted = getTimer();
      }

      private function onClose(event:Event) : void { this.close(); }
      private function onIOError(event:IOErrorEvent) : void { this.fail("SOCKET_ERROR"); }
      private function onSecurityError(event:SecurityErrorEvent) : void { this.fail("SOCKET_SECURITY_ERROR"); }
   }
}
